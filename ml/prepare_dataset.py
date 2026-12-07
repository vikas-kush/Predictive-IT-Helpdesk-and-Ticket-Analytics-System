import os
import random
import pandas as pd

SEED = 42
random.seed(SEED)

# Realistic IT support templates aligned with database categories & priorities
TICKET_TEMPLATES = {
    "Hardware": [
        ("Laptop battery draining rapidly", "My work laptop battery drops from 100% to 15% within 40 minutes even on power saver mode.", "Medium", (4.0, 12.0)),
        ("External monitor flickering on HDMI", "Second Dell monitor keeps flickering and going black every few minutes when connected via dock.", "Low", (3.0, 10.0)),
        ("Desktop workstation won't boot", "Workstation powers on with fans spinning but screen stays black and emits three beep codes.", "Critical", (1.5, 5.0)),
        ("Keyboard keys stuck and unresponsive", "Several keys on my MacBook keyboard are sticking and double-typing characters.", "Low", (6.0, 18.0)),
        ("Office floor printer paper jam error", "4th floor HP LaserJet displays persistent Jam in Tray 2 error despite clearing all paper.", "Medium", (2.0, 8.0)),
        ("Headset microphone not detected", "USB headset audio works but microphone is not recognized during Teams calls.", "Low", (1.5, 6.0)),
    ],
    "Software": [
        ("Excel crashes when opening large CSV", "Microsoft Excel freezes and closes unexpectedly whenever I open reports larger than 50MB.", "Medium", (2.0, 7.0)),
        ("Request installation of Docker Desktop", "Need Docker Desktop and WSL2 enabled on my developer machine for container testing.", "Low", (4.0, 14.0)),
        ("Adobe Acrobat license expired error", "Getting sign-in required and subscription expired popup when editing PDF documents.", "Medium", (1.5, 5.0)),
        ("ERP billing module throwing 500 error", "Finance team cannot generate invoices; ERP portal returns internal server error on submit.", "Critical", (1.0, 4.0)),
        ("VS Code Python extension failing", "IntelliSense and debugger fail to attach after recent IDE update on Windows 11.", "Low", (2.0, 6.0)),
        ("Browser freezing on internal web app", "Chrome consumes 95% memory and crashes when loading the customer analytics dashboard.", "Medium", (2.5, 8.0)),
    ],
    "Network": [
        ("VPN disconnects every 10 minutes", "Cisco AnyConnect VPN drops connection repeatedly while working remotely on home fiber.", "High", (1.5, 5.5)),
        ("No Wi-Fi internet access in Conference Room B", "Connected to corporate Wi-Fi SSID but browser shows DNS_PROBE_FINISHED_NO_INTERNET.", "High", (1.0, 4.0)),
        ("Slow file transfer on shared network drive", "Uploading project folders to the Z: network share takes over 30 minutes for 200MB.", "Medium", (3.0, 10.0)),
        ("Cannot reach internal staging server", "Ping and SSH to staging-db.corp.local time out from the engineering subnet.", "High", (1.5, 4.5)),
        ("Ethernet wall port has no link light", "Plugged docking station into desk RJ45 port 14B and network adapter shows cable unplugged.", "Medium", (2.0, 7.5)),
    ],
    "Access & Security": [
        ("Locked out of Active Directory account", "Entered wrong password three times after vacation and Windows login says account locked.", "High", (0.5, 2.0)),
        ("Need read/write access to Finance SharePoint", "Manager approved access to Q4 Budget folder on SharePoint; please grant permissions.", "Medium", (1.5, 5.0)),
        ("MFA authenticator app lost on new phone", "Replaced my mobile phone and need multi-factor authentication reset for SSO login.", "High", (0.5, 2.5)),
        ("Suspicious phishing email received", "Received an urgent invoice email from an external sender asking for Okta credentials.", "Critical", (0.5, 2.0)),
        ("Admin privileges needed for SDK install", "Need temporary local administrator rights to install required database drivers.", "Medium", (2.0, 6.0)),
    ],
    "Email & Communication": [
        ("Outlook not syncing new emails", "Desktop Outlook says Connected to Microsoft Exchange but new messages stopped arriving.", "High", (1.0, 4.0)),
        ("Shared mailbox missing from sidebar", "Cannot see support@company.com shared inbox in Outlook web or desktop client.", "Medium", (1.5, 5.0)),
        ("Calendar invites not sending externally", "External clients are not receiving Teams meeting invitations sent from my calendar.", "Medium", (2.0, 6.5)),
        ("Slack notifications delayed on desktop", "Desktop notifications arrive 15 minutes late even though Do Not Disturb is disabled.", "Low", (2.0, 7.0)),
        ("Distribution list update request", "Please add three new onboarding engineers to the all-backend@company.com mailing list.", "Low", (1.0, 4.0)),
    ],
    "Other": [
        ("New hire IT equipment onboarding checklist", "Setting up workstation, badges, and desk peripherals for new analyst starting Monday.", "Medium", (6.0, 16.0)),
        ("Desk relocation cable management", "Moving from cubicle 3A to 3F next week and need IT assistance relocating dual monitors.", "Low", (5.0, 14.0)),
        ("General inquiry about software procurement", "Asking about approved vendor list for purchasing diagramming tools for product team.", "Low", (4.0, 12.0)),
    ],
}

VARIATIONS = [
    "Please assist as soon as possible.",
    "Happening since this morning's Windows update.",
    "Already tried restarting my computer twice.",
    "Affecting my daily deliverables.",
    "Error persists across multiple attempts.",
    "Urgent help needed before client demo.",
    "Let me know if logs or screenshots are needed.",
]

PRIORITY_MULTIPLIER = {
    "Critical": 0.65,
    "High": 0.85,
    "Medium": 1.0,
    "Low": 1.25,
}


def build_dataset(num_samples: int = 1200, output_path: str = "ml/data/it_tickets_dataset.csv") -> pd.DataFrame:
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    rows = []

    categories = list(TICKET_TEMPLATES.keys())
    for i in range(1, num_samples + 1):
        category = random.choice(categories)
        title, base_desc, default_prio, (min_h, max_h) = random.choice(TICKET_TEMPLATES[category])

        # Add natural lexical variation so TF-IDF learns generalizable patterns
        extra = random.choice(VARIATIONS)
        priority = random.choices(
            ["Low", "Medium", "High", "Critical"],
            weights=[0.20, 0.45, 0.25, 0.10],
        )[0] if random.random() < 0.35 else default_prio

        base_hours = random.uniform(min_h, max_h) * PRIORITY_MULTIPLIER[priority]
        resolution_hours = round(max(0.5, base_hours + random.normalvariate(0, 0.4)), 2)

        rows.append(
            {
                "ticket_id": i,
                "title": title,
                "description": f"{base_desc} {extra}",
                "priority": priority,
                "category": category,
                "resolution_hours": resolution_hours,
            }
        )

    df = pd.DataFrame(rows)
    df.to_csv(output_path, index=False)
    print(f"Saved {len(df)} records to {output_path}")
    print("\nCategory Distribution:\n", df["category"].value_counts())
    print("\nAverage Resolution Hours by Priority:\n", df.groupby("priority")["resolution_hours"].mean().round(2))
    return df


if __name__ == "__main__":
    build_dataset()
