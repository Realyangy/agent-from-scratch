import json
from pathlib import Path
from datetime import datetime, timezone

class MemoryManager:
    def __init__(self, path):

        # 记忆文件的保存位置
        self.path = Path(path)


    # 读取记忆文件
    def load(self):

        # 记忆文件不存在
        if not self.path.exists():
            return {
                "memories": [],
                "conversationHistory": []
            }

        data = json.loads(self.path.read_text(encoding="utf-8"))
        if "memories" not in data:
            converted = {
                "memories": [],
                "conversationHistory": []
            }

            for item in data.get("facts", []):
                raw = str(item.get("content", ""))
                key, _, value = raw.partition(":")
                converted["memories"].append({
                    "type": "fact",
                    "key": key.strip() or "unknown",
                    "value": (value or raw).strip(),
                    "source": "migration",
                    "timestamp": item.get("timestamp") or self._now(),
                })
            
            for key, value in data.get("preferences", {}).items():
                converted["memories"].append({
                    "type": "preference",
                    "key": str(key),
                    "value": str(value),
                    "source": "migration",
                    "timestamp": self._now(),
                })
            self.save(converted)
            return converted
        
        data.setdefault("conversationHistory", [])
        return data


    # 获取当前时间，记录当前记忆的创建或者更新时间
    @staticmethod
    def _now():
        return datetime.now(timezone.utc).isoformat()


    # 将记忆写入JSON文件：先写入临时文件，再写入正式文件
    def save(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary = self.path.with_name(self.path.name + ".tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        temporary.replace(self.path)


    # 更新记忆
    def add_memory(self, type, key, value):
        kind, normalized_key, normalized_value = type.strip().lower(), key.strip().lower(), value.strip()
        if kind not in {"fact", "preference"}:
            raise ValueError("type must be 'fact' or 'preference'")
        if not normalized_key or not normalized_value:
            raise ValueError("key and value cannot be empty")

        data = self.load()
        for item in data["memories"]:
            if item["type"] == kind and item["key"].lower() == normalized_key:
                if item["value"] == normalized_value:
                    return f"Skipped duplicate memory: {normalized_key}"
                item.update(value=normalized_value, timestamp=self._now(), source="user")
                self.save(data)
                return f"Updated memory: {normalized_key} = {normalized_value}"

        data["memories"].append({
            "type": kind,
            "key": normalized_key,
            "value": normalized_value,
            "source": "user",
            "timestamp": self._now(),
        })
        self.save(data)
        return f"Saved memory: {normalized_key} = {normalized_value}"


    # 将保存的记忆整理成文本，便于放入提示词
    def summary(self):
        data = self.load()
        lines = ["=== LONG-TERM MEMORY ==="]
        for kind, heading in (("fact", "Known facts"), ("preference", "Preferences")):
            items = [m for m in data["memories"] if m["type"] == kind]
            if items:
                lines.append(heading + ":")
                lines.extend(f"- {m['key']}: {m['value']}" for m in items)
        return "\n".join(lines)
