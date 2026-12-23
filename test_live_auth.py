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

    print("Login status:", login.status_code)

    if login.status_code == 200:
        token = login.json()["access_token"]

        me = client.get(
            f"{base_url}/api/auth/me",
            headers={"Authorization": f"Bearer {token}"}
        )

        print("Auth status:", me.status_code)
        print("Auth response:", me.text)

        if me.status_code == 200:
            stats = client.get(
                f"{base_url}/api/dashboard/stats",
                headers={"Authorization": f"Bearer {token}"}
            )
            print("Dashboard status:", stats.status_code)
            print("Dashboard response:", stats.text)
    else:
        print("Login response:", login.text)
