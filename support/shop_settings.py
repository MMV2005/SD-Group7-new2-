from settings import ASSETS

# Admin access code and shop catalog. Optional entry fields configure custom assets or unlock rules.
CODE_ADMIN = "admin"
SKINS = {"classic": {"name": "Classic Leprechaun", "price": 0}, "stone": {"name": "Stone Leprechaun", "price": 1000}, "gold": {"name": "Gold Leprechaun", "price": 10000}, "mcgregor": {"name": "McGregor", "price": 15000, "mystery": True}, "jensen": {"name": "Jensen Huang", "folder": "jensen huang", "price": 15000, "mystery": True}, "el_professor": {"name": "El Professor", "folder": "el professor", "portrait": "portrait.jpg", "frame_start": 1, "unlock_distance": 8000, "mystery": True, "rarity": "legendary",}}

def skin_folder(skin):
    # Return the configured asset folder, or use the skin key as a fallback.
    # Fall back to the skin identifier when no custom folder is declared.
    return ASSETS / "Skins" / SKINS[skin].get("folder", skin)
