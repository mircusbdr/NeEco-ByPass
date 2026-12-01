# NetEco Local HTTPS Server

A local Python HTTPS server for testing Huawei NetEco authentication. It listens on `127.0.0.1:32800` and returns a fixed test response from the token endpoint.

## Installation and startup

Place `netserver.py` and `requirements.txt` in the same directory. Open a terminal in that directory and run:

```powershell
python -m pip install -r requirements.txt
python netserver.py
```

If both TLS files are missing, the server generates a self-signed certificate (`client.crt`) and a private key (`client.key`) next to the script. It reuses the pair on subsequent runs. If only one of the files is present, startup fails.

## Application setup

After startup, copy the generated `PMS` folder into your application. It contains `PMS/32800_CA.cer`, a byte-for-byte PEM copy of the public certificate `client.crt`. Keep the private key `client.key` next to the server and exclude it from Git.

## Verify the server

From the project directory, run:

```powershell
curl.exe --cacert PMS/32800_CA.cer https://127.0.0.1:32800/
```

The expected response is `{"description":"server_running"}`. The `POST /rest/neteco/appauthen/v1/smapp/app/token` endpoint returns fixed test credentials. Press `Ctrl+C` to stop the server.

## Python modules

- `cryptography` is the only external dependency. It generates the RSA private key and X.509 certificate.
- `http.server` and `ssl` provide the HTTP server and TLS support.
- `json`, `logging`, `datetime`, `ipaddress`, `os`, `pathlib`, and `tempfile` are part of the Python standard library.
