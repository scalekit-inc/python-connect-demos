# Salesforce SOAP APIs through the Scalekit proxy (Python)

Examples that call the Salesforce **Partner** SOAP API through the Scalekit proxy with
[`scalekit-sdk-python`](https://pypi.org/project/scalekit-sdk-python/), including
`merge()` — the operation Salesforce offers only over SOAP.

Scalekit adds the Salesforce session to every SOAP request for you. You send the
envelope; you never handle the access token.

## Files

| File | What it does |
|---|---|
| `partner_get_user_info.py` | Read-only. Calls Partner `getUserInfo()` and prints the user and org. Run it first to check your setup. |
| `partner_merge.py` | Merges duplicate Accounts with Partner `merge()`. Creates two test Accounts, merges them, confirms the duplicate is gone, and cleans up. |
| `metadata_describe.py` | Read-only. Calls Metadata `describeMetadata()` and lists the metadata types. |
| `common.py` | Shared setup: client, API version, and the SOAP request helper. |

## How to call the Partner SOAP API

### 1. Send the request to the Partner endpoint

```python
response = actions.request(
    connection_name=CONNECTION_NAME,
    identifier=IDENTIFIER,
    method="POST",
    path=f"/services/Soap/u/{api_version}",   # u = Partner API
    raw_body=envelope.encode("utf-8"),
    headers={
        "Content-Type": "text/xml; charset=UTF-8",
        "SOAPAction": '""',                    # required by Salesforce; value is ignored
    },
)
```

`api_version` is the org's API version without the `v`, for example `66.0`. The
examples read it from the connected account (`get_api_version` in `common.py`).

### 2. Declare the Partner namespace on `<soapenv:Header>`

Scalekit adds the `SessionHeader` inside `<soapenv:Header>`. Declare the Partner
namespace as the **default namespace** on that element, so the `SessionHeader` is
in the Partner namespace that Salesforce expects:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:urn="urn:partner.soap.sforce.com">
  <soapenv:Header xmlns="urn:partner.soap.sforce.com"/>
  <soapenv:Body>
    <urn:getUserInfo/>
  </soapenv:Body>
</soapenv:Envelope>
```

The important line is:

```xml
<soapenv:Header xmlns="urn:partner.soap.sforce.com"/>
```

Rules:

- **Do not** add your own `<SessionHeader>`. Scalekit adds it.
- Use any prefix you like for the body elements (`urn:` above).
- If your envelope has no `<soapenv:Header>`, add one as shown. If it already has
  one (for example with other Salesforce headers), add the `xmlns` attribute to it.

Without the default namespace on `<soapenv:Header>`, Salesforce rejects the call with
`INVALID_SESSION_ID: Invalid Session ID found in SessionHeader: Illegal Session`.

### Example: merge duplicate records

```xml
<?xml version="1.0" encoding="UTF-8"?>
<soapenv:Envelope xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
                  xmlns:urn="urn:partner.soap.sforce.com"
                  xmlns:urn1="urn:sobject.partner.soap.sforce.com">
  <soapenv:Header xmlns="urn:partner.soap.sforce.com"/>
  <soapenv:Body>
    <urn:merge>
      <urn:request>
        <urn:masterRecord>
          <urn1:type>Account</urn1:type>
          <urn1:Id>001_MASTER_ID</urn1:Id>
        </urn:masterRecord>
        <urn:recordToMergeIds>001_DUPLICATE_ID</urn:recordToMergeIds>
      </urn:request>
    </urn:merge>
  </soapenv:Body>
</soapenv:Envelope>
```

- `masterRecord` is the record you keep. Set `<urn1:type>` to the object (`Account`,
  `Contact`, `Lead` or `Case`) and `<urn1:Id>` to its ID.
- `recordToMergeIds` is a record to merge into the master. You can send up to two.
- Salesforce deletes the merged records and moves them to the Recycle Bin.

See the Salesforce [`merge()`](https://developer.salesforce.com/docs/atlas.en-us.api.meta/api/sforce_api_calls_merge.htm)
reference for all options.

### Metadata API

The Metadata API (`/services/Soap/m/<version>`) needs no namespace on
`<soapenv:Header>`. Declare the Metadata namespace on the envelope as usual — see
`metadata_describe.py`.

## Setup

```bash
git clone https://github.com/scalekit-inc/python-connect-demos.git
cd python-connect-demos/proxy/salesforce-soap
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Create your `.env` from the example and fill in your values:

```bash
cp .env.example .env
```

```dotenv
SCALEKIT_ENVIRONMENT_URL=https://your-auth-domain
SCALEKIT_CLIENT_ID=xxxxxx
SCALEKIT_CLIENT_SECRET=xxxxxxxx
SALESFORCE_CONNECTION_NAME=salesforce-xxxxxx
SALESFORCE_IDENTIFIER=user@example.com
```

`.env` is gitignored, so your credentials stay out of version control.

You also need a Salesforce connected account for `SALESFORCE_IDENTIFIER` on that connection.

## Run

```bash
python partner_get_user_info.py
python partner_merge.py
python metadata_describe.py
```

## Notes

- Requires Python 3.11+.
- `partner_merge.py` writes to Salesforce, but only to the two Accounts it creates.
- The Salesforce user needs the **API Enabled** permission.
