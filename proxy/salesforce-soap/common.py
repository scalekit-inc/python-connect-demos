"""
Shared setup for the Salesforce SOAP examples.

Loads credentials from .env, creates the Scalekit client, and provides helpers
to read the Salesforce API version and send a SOAP envelope through the proxy.
"""

import os
import re

from dotenv import load_dotenv
import scalekit.client as scalekit_sdk

load_dotenv()

ENV_URL = os.getenv("SCALEKIT_ENVIRONMENT_URL")
CLIENT_ID = os.getenv("SCALEKIT_CLIENT_ID")
CLIENT_SECRET = os.getenv("SCALEKIT_CLIENT_SECRET")

# Your Salesforce connection name from the Scalekit dashboard and your user ID
CONNECTION_NAME = os.getenv("SALESFORCE_CONNECTION_NAME")
IDENTIFIER = os.getenv("SALESFORCE_IDENTIFIER")

SOAP_ENV_NS = "http://schemas.xmlsoap.org/soap/envelope/"
PARTNER_NS = "urn:partner.soap.sforce.com"
PARTNER_SOBJECT_NS = "urn:sobject.partner.soap.sforce.com"
METADATA_NS = "http://soap.sforce.com/2006/04/metadata"


def get_actions():
    client = scalekit_sdk.ScalekitClient(ENV_URL, CLIENT_ID, CLIENT_SECRET)
    return client.actions


def get_api_version(actions):
    # The connected account stores the org's API version, e.g. "v66.0".
    # SOAP URLs use it without the "v" prefix, e.g. /services/Soap/u/66.0
    result = actions.get_connected_account_details(
        connection_name=CONNECTION_NAME,
        identifier=IDENTIFIER,
    )
    return result.connected_account.api_config.get("version").lstrip("v")


def soap_request(actions, path, envelope, soap_action='""'):
    # Scalekit adds the SessionHeader with the connected account's token —
    # do not put your own SessionHeader in the envelope.
    return actions.request(
        connection_name=CONNECTION_NAME,
        identifier=IDENTIFIER,
        method="POST",
        path=path,
        raw_body=envelope.encode("utf-8"),
        headers={
            "Content-Type": "text/xml; charset=UTF-8",
            "SOAPAction": soap_action,
        },
        timeout=60,
    )


def tag(xml, name):
    # Returns the text of the first <name> or <prefix:name> element, or "".
    m = re.search(rf"<(?:\w+:)?{name}>(.*?)</(?:\w+:)?{name}>", xml, re.S)
    return m.group(1) if m else ""


def print_fault(body):
    fault = tag(body, "faultcode") or tag(body, "statusCode")
    message = tag(body, "faultstring") or tag(body, "message")
    print(f"  Failed — {fault or '-'}: {message or '-'}")
    print(f"  Response (first 800 chars): {body[:800]}")
