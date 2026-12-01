from settings import ASSETS

CODE_ADMIN = "admin"
SKINS = {"classic": {"name": "Classic Leprechaun", "price": 0}, "stone": {"name": "Stone Leprechaun", "price": 1000}, "gold": {"name": "Gold Leprechaun", "price": 100000}, "mcgregor": {"name": "McGregor", "price": 5000, "mystery": True}, "jensen": {"name": "Jensen Huang", "folder": "jensen huang", "price": 10000, "mystery": True}, "el_professor": {"name": "El Professor", "folder": "el professor", "portrait": "portrait.jpg", "frame_start": 1, "price": 10000, "mystery": True, "rarity": "legendary",},}


def skin_folder(skin):
    return ASSETS / "Skins" / SKINS[skin].get("folder", skin)
