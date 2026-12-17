"""
Salesforce Partner SOAP API — merge() through the Scalekit proxy.

Salesforce offers merge() only over SOAP. This script merges duplicate Account
records end to end:

1. Create two test Accounts with the salesforce_account_create tool.
2. Merge the duplicate into the master with Partner SOAP merge().
3. Confirm with the salesforce_account_get tool that the duplicate is gone.
   Salesforce deletes merged records, so the expected result is NOT_FOUND.
4. Delete the master with the salesforce_account_delete tool (cleanup).

The script changes only the two Accounts it creates. Merged and deleted records
go to the Salesforce Recycle Bin.

Partner envelopes declare the Partner namespace as the default namespace on
<soapenv:Header>. Scalekit adds the SessionHeader inside that Header, and it
takes the Partner namespace from there.

Run:
    python partner_merge.py
"""

import sys
import time

from common import (
    CONNECTION_NAME,
    IDENTIFIER,
    PARTNER_NS,
    PARTNER_SOBJECT_NS,
    SOAP_ENV_NS,
    get_actions,
    get_api_version,
    print_fault,
    soap_request,
    tag,
)


def merge_envelope(master_id, duplicate_id):
    # masterRecord is a Partner sObject: <type> names the object, <Id> the record.
    # Add more <urn:recordToMergeIds> elements to merge up to two duplicates at once.
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="{SOAP_ENV_NS}" xmlns:urn="{PARTNER_NS}" xmlns:urn1="{PARTNER_SOBJECT_NS}">
  <soapenv:Header xmlns="{PARTNER_NS}"/>
  <soapenv:Body>
    <urn:merge>
      <urn:request>
        <urn:masterRecord>
          <urn1:type>Account</urn1:type>
          <urn1:Id>{master_id}</urn1:Id>
        </urn:masterRecord>
        <urn:recordToMergeIds>{duplicate_id}</urn:recordToMergeIds>
      </urn:request>
    </urn:merge>
  </soapenv:Body>
</soapenv:Envelope>"""


def execute_tool(actions, tool_name, tool_input):
    response = actions.execute_tool(
        tool_name=tool_name,
        connection_name=CONNECTION_NAME,
        identifier=IDENTIFIER,
        tool_input=tool_input,
    )
    return response.data


def create_account(actions, name):
    data = execute_tool(actions, "salesforce_account_create", {"Name": name})
    account_id = data.get("id") or data.get("Id")
    if not account_id:
        raise RuntimeError(f"salesforce_account_create returned no id: {data}")
    return account_id


def merge(actions, api_version, master_id, duplicate_id):
    # Partner SOAP endpoint: /services/Soap/u/<version>
    response = soap_request(
        actions,
        f"/services/Soap/u/{api_version}",
        merge_envelope(master_id, duplicate_id),
    )
    body = response.text
    print(f"\nmerge — HTTP {response.status_code}")

    if response.status_code == 200 and "mergeResponse" in body and tag(body, "success") == "true":
        print(f"  Master:  {tag(body, 'id')}")
        print(f"  Merged:  {tag(body, 'mergedRecordIds')}")
        return True

    print_fault(body)
    return False


def confirm_deleted(actions, duplicate_id):
    try:
        data = execute_tool(actions, "salesforce_account_get", {"account_id": duplicate_id, "fields": "Id,Name"})
        print(f"\nDuplicate {duplicate_id} still exists after merge: {data}")
    except Exception as e:
        if "NOT_FOUND" in str(e):
            print(f"\nDuplicate {duplicate_id} returned NOT_FOUND — merge deleted it, as expected.")
        else:
            print(f"\nCould not check duplicate {duplicate_id}: {e}")


def main():
    actions = get_actions()
    api_version = get_api_version(actions)
    print(f"Salesforce API version: {api_version}")

    stamp = time.strftime("%Y%m%d-%H%M%S")
    master_id = create_account(actions, f"Scalekit merge demo {stamp} master")
    duplicate_id = create_account(actions, f"Scalekit merge demo {stamp} duplicate")
    print(f"Created master {master_id} and duplicate {duplicate_id}")

    merged = False
    try:
        merged = merge(actions, api_version, master_id, duplicate_id)
        if merged:
            confirm_deleted(actions, duplicate_id)
    finally:
        # Cleanup: delete the master, and the duplicate too if the merge did not run
        for record_id in (master_id,) if merged else (master_id, duplicate_id):
            try:
                execute_tool(actions, "salesforce_account_delete", {"account_id": record_id})
                print(f"Cleanup: deleted {record_id}")
            except Exception as e:
                print(f"Cleanup: could not delete {record_id}: {e}")

    return 0 if merged else 1


if __name__ == "__main__":
    sys.exit(main())
