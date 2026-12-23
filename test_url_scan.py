import getpass
import httpx

base_url = "http://127.0.0.1:8000"

email = input("Registered email: ").strip()
password = getpass.getpass("Password: ")

with httpx.Client() as client:
    login = client.post(
        f"{base_url}/api/auth/login",
        json={"email": email, "password": password}
    )

    print("Login:", login.status_code)

    if login.status_code != 200:
        print(login.text)
        raise SystemExit

    token = login.json()["access_token"]

    response = client.post(
        f"{base_url}/api/url/analyze",
        headers={"Authorization": f"Bearer {token}"},
        json={"url": "http://192.168.1.100/verify-account"}
    )

    print("URL scan status:", response.status_code)
    print("URL scan response:", response.text)

    if response.status_code == 200:
        dashboard = client.get(
            f"{base_url}/api/dashboard/stats",
            headers={"Authorization": f"Bearer {token}"}
        )
        print("Dashboard status:", dashboard.status_code)
        print("Dashboard response:", dashboard.text)
