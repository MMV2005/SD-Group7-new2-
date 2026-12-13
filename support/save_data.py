# Profile persistence shared by the menu, shop, and completed runs.
import json
from pathlib import Path
from tempfile import NamedTemporaryFile

from support.shop_settings import CODE_ADMIN, SKINS
from settings import ROOT

PROFILE_FILE = ROOT / "profile.json"
LEGACY_PROFILE_FILE = ROOT / "sauvegarde.json"
LEGACY_PROFILE_KEYS = {"pieces": "wallet", "acquis": "owned", "equipe": "selected"}

def read_json(path):
    # Read UTF-8 JSON while accepting an optional byte-order mark.
    return json.loads(path.read_text(encoding="utf-8-sig"))

class Profile:
    def __init__(self, file=PROFILE_FILE):
        self.file = Path(file)
        source = self.file
        # Import the previous profile file only when the current one is absent.
        if self.file.name == PROFILE_FILE.name and not source.exists():
            legacy_profile = self.file.with_name(LEGACY_PROFILE_FILE.name)
            if legacy_profile.exists():
                source = legacy_profile
        data = read_json(source) if source.exists() else {}

        # Translate legacy profile keys here so the rest of the game uses English keys.
        for legacy_key, current_key in LEGACY_PROFILE_KEYS.items():
            if legacy_key in data:
                data.setdefault(current_key, data[legacy_key])
                del data[legacy_key]

        # Migrate older shop and score files into the unified profile format.
        if data.get("version") != 1:
            legacy_shop_file = self.file.with_name("boutique.json")
            if legacy_shop_file.exists() and (not data or data.get("version") == 0):
                legacy_shop = read_json(legacy_shop_file)
                data.update(wallet=legacy_shop["pieces"], owned=legacy_shop["acquis"], selected=legacy_shop["equipe"])
            scores = list(data.get("scores", []))
            legacy_record_file = self.file.with_name("record.json")
            if legacy_record_file.exists():
                best_score = read_json(legacy_record_file).get("best", 0)
                # Merge a legacy record only when it is positive and not already saved.
                if best_score > 0 and best_score not in scores:
                    scores.append(best_score)
            data.update(version=1, scores=sorted(scores, reverse=True)[:5])

        # Merge defaults first so absent keys stay distinguishable from explicit zero and None values.
        self.data = {"wallet": 0, "owned": ["classic"], "selected": "classic", "scores": [], "last_score": None, "last_run": "", "sound": True, "admin": False, "admin_skin": None, **data}
        # Ensure the equipped skin is always both owned and present in the catalog.
        if "classic" not in self.data["owned"]:
            self.data["owned"].append("classic")
        if self.data["selected"] not in self.data["owned"] or self.data["selected"] not in SKINS:
            self.data["selected"] = "classic"
        if not self.file.exists() or self.data != read_json(self.file):
            self._save()
        self.unlock_distance_skins(self.high_score)

    def _save(self, **changes):
        # Write beside the destination, then replace it atomically to avoid partial profiles.
        updated_data = {**self.data, **changes}
        with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.file.parent, suffix=".tmp", delete=False) as file:
            temporary_file = Path(file.name)
            try:
                json.dump(updated_data, file, indent=2, ensure_ascii=False)
                file.write("\n")
            except Exception:
                # Remove the temporary file if serialization fails, then surface the error.
                file.close()
                temporary_file.unlink(missing_ok=True)
                raise
        try:
            temporary_file.replace(self.file)
        finally:
            temporary_file.unlink(missing_ok=True)
        self.data = updated_data

    @property
    def wallet(self):
        return self.data["wallet"]

    @property
    def admin(self):
        return self.data["admin"]

    @property
    def active_skin(self):
        # An admin preview overrides the saved player selection only in admin mode.
        admin_skin = self.data["admin_skin"]
        return admin_skin if self.admin and admin_skin in SKINS else self.data["selected"]

    @property
    def high_score(self):
        return max(self.data["scores"], default=0)

    @property
    def last_score(self):
        return self.data["last_score"]

    @property
    def sound_enabled(self):
        return self.data["sound"]

    def set_sound_enabled(self, enabled):
        self._save(sound=enabled)

    def is_skin_available(self, skin):
        return skin in SKINS and (self.admin or skin in self.data["owned"])

    def unlock_distance_skins(self, distance):
        # Unlock every eligible skin in one profile update.
        unlocked = [skin for skin, info in SKINS.items() if "unlock_distance" in info and distance >= info["unlock_distance"] and skin not in self.data["owned"]]
        if unlocked:
            self._save(owned=[*self.data["owned"], *unlocked])
        return unlocked

    def buy_skin(self, skin):
        # Check ownership before looking up the price or changing the wallet.
        if self.is_skin_available(skin):
            return ""
        unlock_distance = SKINS[skin].get("unlock_distance")
        if unlock_distance is not None:
            # Distance-gated skins cannot be purchased with coins.
            return f"Reach {unlock_distance:,} m to unlock".replace(",", "'")
        price = SKINS[skin]["price"]
        if self.wallet < price:
            # Report the shortfall without changing the saved wallet.
            return f"Need {price - self.wallet:,} more coins"
        # Save the purchase and wallet deduction atomically in one profile update.
        self._save(wallet=self.wallet - price, owned=self.data["owned"] + [skin])
        return "Skin unlocked!"

    def equip_skin(self, skin):
        # Admin previews affect admin_skin; ordinary selections affect selected.
        if self.is_skin_available(skin) and skin != self.active_skin:
            if self.admin:
                self._save(admin_skin=skin)
            else:
                self._save(selected=skin)

    def unlock_admin_mode(self, code):
        if code != CODE_ADMIN:
            return "Incorrect code"
        self._save(admin=True, admin_skin=self.active_skin)
        return "Admin mode"

    def disable_admin_mode(self):
        self._save(admin=False, admin_skin=None)

    def finish_run(self, run_id, collected_coins, score):
        # A run ID prevents retrying the same game-over event from paying twice.
        if run_id == self.data["last_run"]:
            return
        best_scores = sorted([*self.data["scores"], score], reverse=True)[:5]
        self._save(wallet=self.wallet + collected_coins, scores=best_scores, last_score=score, last_run=run_id)
