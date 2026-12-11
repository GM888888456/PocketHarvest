"""本地存档：JSON 读写（saves/），带版本号与原子写。

存档结构：
    {
      "version": 1,            # 存档格式版本（SAVE_VERSION），不匹配拒绝读取
      "saved_at": "ISO时间",
      "seed": 创建种子,
      "rng_state": [版本, [625个整数], 高斯缓存],   # random.getstate() 的 JSON 形式
      "state": {FarmState.to_dict()}
    }

写入采用 tmp + os.replace 原子替换，避免写一半损坏存档。
保存 RNG 状态使得「读档后继续推进」与「同种子一次性推进」结果完全一致（确定性可测）。
"""
import json
import os
import random
from datetime import datetime

from .config import DEFAULT_SAVE_DIR, SAVE_VERSION, load_game_data
from .day import Farm
from .models import FarmState, SaveError


class SaveManager:
    def __init__(self, save_dir=None):
        self.save_dir = save_dir or DEFAULT_SAVE_DIR

    # -- 路径 ------------------------------------------------------------------

    def path_for(self, slot):
        if not slot or "/" in slot or "\\" in slot or ".." in slot:
            raise SaveError(f"非法存档槽名: {slot!r}")
        return os.path.join(self.save_dir, f"{slot}.json")

    # -- 写存档 ------------------------------------------------------------------

    def save(self, farm, slot="default"):
        """保存 farm 到指定槽位，返回存档文件路径。"""
        path = self.path_for(slot)
        os.makedirs(self.save_dir, exist_ok=True)
        rng_state = farm.rng.getstate()
        payload = {
            "version": SAVE_VERSION,
            "saved_at": datetime.now().isoformat(timespec="seconds"),
            "seed": farm.state.seed,
            "rng_state": [rng_state[0], list(rng_state[1]), rng_state[2]],
            "state": farm.state.to_dict(),
        }
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)  # 原子替换
        return path

    # -- 读存档 ------------------------------------------------------------------

    def load(self, slot="default"):
        """读取存档并重建 Farm；文件缺失/损坏/版本不符抛 SaveError。"""
        path = self.path_for(slot)
        if not os.path.exists(path):
            raise SaveError(f"存档不存在: {path}")
        try:
            with open(path, "r", encoding="utf-8") as f:
                payload = json.load(f)
        except (json.JSONDecodeError, UnicodeDecodeError, OSError) as exc:
            raise SaveError(f"存档文件损坏: {path}（{exc}）") from exc
        if not isinstance(payload, dict):
            raise SaveError(f"存档文件格式错误: {path}")
        version = payload.get("version")
        if version != SAVE_VERSION:
            raise SaveError(
                f"存档版本不匹配: 文件 v{version}，当前程序 v{SAVE_VERSION}（{path}）")
        try:
            state = FarmState.from_dict(payload.get("state") or {})
        except Exception as exc:  # noqa: BLE001 - 数据损坏统一转 SaveError
            raise SaveError(f"存档数据损坏: {exc}") from exc

        rng = random.Random()
        rng_state = payload.get("rng_state")
        if isinstance(rng_state, list) and len(rng_state) == 3:
            rng.setstate((rng_state[0], tuple(rng_state[1]), rng_state[2]))

        return Farm(state, load_game_data(), rng)

    # -- 槽位管理 ---------------------------------------------------------------

    def exists(self, slot="default"):
        return os.path.exists(self.path_for(slot))

    def delete(self, slot="default"):
        path = self.path_for(slot)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False

    def list_slots(self):
        if not os.path.isdir(self.save_dir):
            return []
        return sorted(os.path.splitext(name)[0]
                      for name in os.listdir(self.save_dir)
                      if name.endswith(".json"))