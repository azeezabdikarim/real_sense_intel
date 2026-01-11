#!/usr/bin/env python3
"""Interactive Hue bridge setup and authentication."""

import yaml
import uuid
import warnings
import requests
from pathlib import Path

# Suppress SSL warnings for local Hue bridge connection
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

from hue_entertainment_pykit import Discovery, create_bridge, Entertainment


def pair_with_bridge(ip_address: str) -> dict:
    """
    Pair with Hue bridge by making API request.
    Bridge button must be pressed first.

    Returns dict with username and clientkey.
    """
    url = f"https://{ip_address}/api"
    app_name = f"realsense-hue#{uuid.uuid4().hex[:8]}"

    payload = {
        "devicetype": app_name,
        "generateclientkey": True
    }

    response = requests.post(url, json=payload, verify=False, timeout=10)
    result = response.json()

    # Check for success
    if isinstance(result, list) and len(result) > 0:
        if "success" in result[0]:
            return result[0]["success"]
        elif "error" in result[0]:
            error = result[0]["error"]
            if error.get("type") == 101:
                raise Exception("Link button not pressed. Press the bridge button and try again.")
            raise Exception(f"Bridge error: {error.get('description', 'Unknown error')}")

    raise Exception(f"Unexpected response: {result}")


def main():
    """Run interactive bridge setup."""
    print("=" * 60)
    print("Philips Hue Bridge Setup")
    print("=" * 60)
    print()

    # Discover bridges
    print("Discovering Hue bridges on your network...")
    discovery = Discovery()
    bridges = discovery.discover_bridges()

    if not bridges:
        print("No bridges found. Make sure your Hue bridge is:")
        print("   - Powered on")
        print("   - Connected to the same network as this computer")
        return

    print(f"\nFound {len(bridges)} bridge(s):\n")
    bridge_list = list(bridges.items())

    for i, (name, bridge_info) in enumerate(bridge_list, 1):
        print(f"{i}. {name}")
        ip = getattr(bridge_info, '_ip_address', getattr(bridge_info, 'ip_address', 'unknown'))
        bridge_id = getattr(bridge_info, '_identification', getattr(bridge_info, 'identification', 'unknown'))
        print(f"   IP: {ip}")
        print(f"   ID: {bridge_id}")
        print()

    # Select bridge
    if len(bridge_list) > 1:
        selection = int(input(f"Select bridge (1-{len(bridge_list)}): ")) - 1
    else:
        selection = 0
        print("Using the only bridge found.\n")

    bridge_name, bridge_info = bridge_list[selection]

    # Get bridge info
    ip = getattr(bridge_info, '_ip_address', getattr(bridge_info, 'ip_address', None))
    bridge_id = getattr(bridge_info, '_identification', getattr(bridge_info, 'identification', None))
    swver = getattr(bridge_info, '_swversion', getattr(bridge_info, 'swversion', 1962097030))
    rid = getattr(bridge_info, '_rid', getattr(bridge_info, 'rid', None))

    # Pairing
    print("\n" + "=" * 60)
    print("PAIRING")
    print("=" * 60)
    print("\n1. Press the BUTTON on your Hue bridge NOW")
    print("2. Press Enter here within 30 seconds")
    input("\nPress Enter after pressing the bridge button...")

    print("\nAttempting to pair...")

    try:
        # Pair with bridge via API
        credentials = pair_with_bridge(ip)
        username = credentials.get("username")
        clientkey = credentials.get("clientkey")

        print(f"Paired! Username: {username[:20]}...")

        # Create bridge with credentials
        bridge = create_bridge(
            identification=bridge_id,
            rid=rid or bridge_id,  # Use identification as rid if not available
            ip_address=ip,
            swversion=swver,
            username=username,
            hue_app_id=f"realsense-hue-{uuid.uuid4().hex[:8]}",
            clientkey=clientkey,
            name=bridge_name
        )

        print("Successfully connected to bridge!")

        # Get entertainment areas
        print("\nFetching entertainment areas...")
        ent_service = Entertainment(bridge)
        ent_configs = ent_service.get_entertainment_configs()

        if not ent_configs:
            print("\nNo entertainment areas found!")
            print("   Please create an entertainment area in the Hue app:")
            print("   Settings -> Entertainment areas -> Create area")
            print("\n   Then run this script again.")
            return

        print(f"\nFound {len(ent_configs)} entertainment area(s):\n")
        for i, (ent_id, ent_config) in enumerate(ent_configs.items(), 1):
            print(f"{i}. {ent_config.name}")
            print(f"   Channels: {len(ent_config.channels)}")
            print(f"   Light services: {len(ent_config.light_services)}")
            print()

        # Save credentials
        config_data = {
            'bridge': {
                'identification': bridge_id,
                'rid': rid or bridge_id,
                'ip_address': ip,
                'swversion': swver,
                'username': username,
                'hue_application_id': f"realsense-hue",
                'clientkey': clientkey,
                'name': bridge_name,
                'entertainment_config_id': 0
            }
        }

        # Write to config
        config_path = Path('config/hue_credentials.yaml')
        config_path.parent.mkdir(exist_ok=True)

        with open(config_path, 'w') as f:
            yaml.dump(config_data, f, default_flow_style=False)

        print("\n" + "=" * 60)
        print("Setup complete!")
        print("=" * 60)
        print(f"\nCredentials saved to: {config_path}")
        print("\nNext steps:")
        print("1. Copy config/config.example.yaml to config/config.yaml")
        print("2. Run: python main.py")
        print()

    except Exception as e:
        print(f"\nPairing failed: {e}")
        print("\nTroubleshooting:")
        print("- Make sure you pressed the bridge button")
        print("- Try running the script again")
        print("- Check that your bridge firmware is up to date")


if __name__ == '__main__':
    main()
