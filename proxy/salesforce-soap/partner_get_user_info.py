"""
Salesforce Partner SOAP API — getUserInfo() through the Scalekit proxy.

Calls the read-only Partner operation getUserInfo() and prints the user and org
of the connected account. Use it to confirm that Partner SOAP calls work for
your connection before you run write operations.

Partner envelopes declare the Partner namespace as the default namespace on
<soapenv:Header>. Scalekit adds the SessionHeader inside that Header, and it
takes the Partner namespace from there.

Run:
    python partner_get_user_info.py
"""

import sys

from common import (
    PARTNER_NS,
    SOAP_ENV_NS,
    get_actions,
    get_api_version,
    print_fault,
    soap_request,
    tag,
)

ENVELOPE = f"""<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="{SOAP_ENV_NS}" xmlns:urn="{PARTNER_NS}">
  <soapenv:Header xmlns="{PARTNER_NS}"/>
  <soapenv:Body>
    <urn:getUserInfo/>
  </soapenv:Body>
</soapenv:Envelope>"""


def main():
    actions = get_actions()
    api_version = get_api_version(actions)
    print(f"Salesforce API version: {api_version}")

    # Partner SOAP endpoint: /services/Soap/u/<version>
    response = soap_request(actions, f"/services/Soap/u/{api_version}", ENVELOPE)
    body = response.text
    print(f"\ngetUserInfo — HTTP {response.status_code}")

    if response.status_code == 200 and "getUserInfoResponse" in body:
        print(f"  User:  {tag(body, 'userName')}")
        print(f"  Org:   {tag(body, 'organizationName')} ({tag(body, 'organizationId')})")
        return 0

    print_fault(body)
    return 1


if __name__ == "__main__":
    sys.exit(main())
