# NetEco Local HTTPS Server

Choose either the Windows EXE version or the Python version. Run only one version at a time.

## Windows EXE version

1. Place `NetEcoServer.exe` in the same folder as `BatteryModbusTool.exe`.
2. Close BatteryModbusTool, then open NetEcoServer.
3. NetEco checks the application folder and prepares the required certificate automatically. Follow any messages displayed.
4. Enter **Server IP**, **Username**, and **Password**. If both applications run on the same computer, leave the IP as `127.0.0.1`.
5. Click **Start server** and wait for the **Running** status.
6. Open BatteryModbusTool and connect using the same IP, username, and password. If a port is requested, use `32800`.

Keep NetEco running while using BatteryModbusTool.

To close everything, close BatteryModbusTool first, then click **Stop server** and close NetEco.

## Python version

1. Install Python if it is not already installed.
2. Place `netserver.py` and `requirements.txt` in the same folder.
3. Open a terminal in that folder and install the requirements:

   ```powershell
   python -m pip install -r requirements.txt
   ```

4. Close BatteryModbusTool, then start the server:

   ```powershell
   python netserver.py
   ```

5. Copy the generated `PMS` folder into the BatteryModbusTool folder. If prompted, replace the existing `32800_CA.cer` file.
6. Open BatteryModbusTool and use server IP `127.0.0.1` and port `32800`. This Python version returns a successful test response without checking the username or password.

Keep the terminal open while using BatteryModbusTool. Leave the generated `client.crt` and `client.key` files beside the script.

To close everything, close BatteryModbusTool first, then press **Ctrl+C** in the terminal.
