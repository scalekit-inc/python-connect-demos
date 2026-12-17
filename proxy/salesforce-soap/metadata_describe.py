"""
Salesforce Metadata SOAP API — describeMetadata() through the Scalekit proxy.

Calls the read-only Metadata operation describeMetadata() and prints the
metadata types available in the connected org.

Metadata envelopes need no extra namespace on <soapenv:Header>. Scalekit finds
the Metadata namespace prefix in the envelope and adds the SessionHeader with it.

Run:
    python metadata_describe.py
"""

import re
import sys

from common import (
    METADATA_NS,
    SOAP_ENV_NS,
    get_actions,
    get_api_version,
    print_fault,
    soap_request,
)


def describe_envelope(api_version):
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="{SOAP_ENV_NS}" xmlns:met="{METADATA_NS}">
  <soapenv:Body>
    <met:describeMetadata>
      <met:asOfVersion>{api_version}</met:asOfVersion>
    </met:describeMetadata>
  </soapenv:Body>
</soapenv:Envelope>"""


def main():
    actions = get_actions()
    api_version = get_api_version(actions)
    print(f"Salesforce API version: {api_version}")

    # Metadata SOAP endpoint: /services/Soap/m/<version>
    response = soap_request(
        actions,
        f"/services/Soap/m/{api_version}",
        describe_envelope(api_version),
        soap_action="describeMetadata",
    )
    body = response.text
    print(f"\ndescribeMetadata — HTTP {response.status_code}")

    if response.status_code == 200 and "describeMetadataResponse" in body:
        types = re.findall(r"<xmlName>(.*?)</xmlName>", body)
        print(f"  {len(types)} metadata types, for example: {', '.join(types[:10])}")
        return 0

    print_fault(body)
    return 1


if __name__ == "__main__":
    sys.exit(main())
