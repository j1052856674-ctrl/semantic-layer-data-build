"""Synonym Normalizer —— 确定性同义词归一化器。

将 LLM 输出的原始文本映射到 Registry 中的标准节点。
核心原则：LLM 只管给出原始 entity 文本，归一化由脚本根据同义词库完成。
"""

import json
from pathlib import Path

from registry import Registry


class SynonymNormalizer:
    """确定性同义词归一化器。"""

    def __init__(self, registry: Registry | None = None):
        self.registry = registry
        # 加载同义词库: {canonical: [alias1, alias2, ...]}
        self._synonym_map = self._build_synonym_map()
        # 构建倒排索引: {alias: canonical}
        self._alias_to_canonical = {}
        for canonical, aliases in self._synonym_map.items():
            for alias in aliases:
                self._alias_to_canonical[alias] = canonical
        # Registry 中的标准节点和指标 ID
        self._ontology_ids = set()
        self._metric_ids = set()
        if registry:
            self._ontology_ids = {n.get("id", "") for n in registry.ontology_nodes}
            self._metric_ids = {m.get("id", "") for m in registry.metric_index}

    def _build_synonym_map(self) -> dict[str, list[str]]:
        """从 synonyms.jsonl 加载同义词库。"""
        synonym_map = {}
        synonyms_path = Path(__file__).resolve().parents[2] / "data" / "semantic-registry" / "synonyms.jsonl"
        if not synonyms_path.exists():
            return synonym_map
        try:
            with open(synonyms_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    entry = json.loads(line)
                    canonical = entry.get("canonical", "")
                    aliases = entry.get("aliases", [])
                    if canonical:
                        synonym_map[canonical] = aliases
        except (json.JSONDecodeError, FileNotFoundError):
            pass
        return synonym_map

    def normalize_entity(self, text: str) -> str | None:
        """将原始文本归一化为标准 Ontology 节点 ID。

        匹配优先级：
        1. 直接匹配 canonical
        2. 别名匹配
        3. 模糊匹配（编辑距离）
        """
        if not text:
            return None

        text = text.strip()

        # 1. 直接匹配 canonical
        if text in self._synonym_map:
            return text

        # 2. 别名匹配
        if text in self._alias_to_canonical:
            return self._alias_to_canonical[text]

        # 3. 模糊匹配（编辑距离 < 3 或前缀匹配）
        return self._fuzzy_match(text)

    def normalize_metric(self, text: str) -> str | None:
        """将原始文本归一化为标准指标 ID。"""
        if not text:
            return None

        text = text.strip()

        # 直接匹配 metric_index 中的 name / aliases
        if self.registry:
            for m in self.registry.metric_index:
                if m.get("name", "") == text:
                    return m.get("id", "")
                if text in m.get("aliases", []):
                    return m.get("id", "")

        # 模糊匹配
        if self.registry:
            for m in self.registry.metric_index:
                if self._levenshtein(text, m.get("name", "")) <= 2:
                    return m.get("id", "")
        return None

    def _fuzzy_match(self, text: str) -> str | None:
        """模糊匹配：编辑距离 < 3 或前缀匹配。"""
        best_match = None
        best_score = float("inf")

        # 检查所有 aliases
        for alias, canonical in self._alias_to_canonical.items():
            score = self._levenshtein(text, alias)
            if score < best_score:
                best_score = score
                best_match = canonical

        # 阈值：编辑距离 < 3
        if best_score < 3:
            return best_match

        # 前缀匹配：text 是 alias 的前缀或 vice versa
        for alias, canonical in self._alias_to_canonical.items():
            if text in alias or alias in text:
                return canonical

        return None

    @staticmethod
    def _levenshtein(s1: str, s2: str) -> int:
        """计算编辑距离。"""
        if len(s1) < len(s2):
            return SynonymNormalizer._levenshtein(s2, s1)
        if len(s2) == 0:
            return len(s1)

        previous_row = range(len(s2) + 1)
        for i, c1 in enumerate(s1):
            current_row = [i + 1]
            for j, c2 in enumerate(s2):
                insertions = previous_row[j + 1] + 1
                deletions = current_row[j] + 1
                substitutions = previous_row[j] + (c1 != c2)
                current_row.append(min(insertions, deletions, substitutions))
            previous_row = current_row

        return previous_row[-1]

    def validate_ontology_id(self, node_id: str) -> bool:
        """校验 Ontology 节点 ID 是否存在于 Registry 中。"""
        return node_id in self._ontology_ids

    def validate_metric_id(self, metric_id: str) -> bool:
        """校验指标 ID 是否存在于 Registry 中。"""
        return metric_id in self._metric_ids

    def auto_correct_ontology(self, invalid_id: str) -> str | None:
        """自动纠错：用模糊匹配找到最接近的现有节点。"""
        best_match = None
        best_score = float("inf")

        for node_id in self._ontology_ids:
            score = self._levenshtein(invalid_id, node_id)
            if score < best_score:
                best_score = score
                best_match = node_id

        # 阈值：编辑距离 < 5（Ontology ID 通常较长）
        if best_score < 5:
            return best_match
        return None

    def auto_correct_metric(self, invalid_id: str) -> str | None:
        """自动纠错：用模糊匹配找到最接近的现有指标。"""
        best_match = None
        best_score = float("inf")

        for metric_id in self._metric_ids:
            score = self._levenshtein(invalid_id, metric_id)
            if score < best_score:
                best_score = score
                best_match = metric_id

        if best_score < 5:
            return best_match
        return None