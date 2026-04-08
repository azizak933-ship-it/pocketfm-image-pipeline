from datetime import datetime
from pydantic import BaseModel, Field
from utils.hasher import compute_sha256


class SinglePrompt(BaseModel):
    index: int
    text: str
    sha256: str = ""

    def model_post_init(self, __context) -> None:
        if not self.sha256:
            self.sha256 = compute_sha256(self.text)

    def verify_integrity(self) -> bool:
        return self.sha256 == compute_sha256(self.text)


class RowPrompts(BaseModel):
    row_id: str
    row_index: int
    input_data: dict[str, str] = Field(description="Original row data fed to Claude")
    raw_response: str = Field(description="Exact raw response from Claude, unmodified")
    prompts: list[SinglePrompt] = Field(description="3-6 parsed prompts")
    aggregate_hash: str = ""
    generated_at: datetime = Field(default_factory=datetime.now)

    def model_post_init(self, __context) -> None:
        if not self.aggregate_hash and self.prompts:
            self.aggregate_hash = self._compute_aggregate_hash()

    def _compute_aggregate_hash(self) -> str:
        concatenated = "".join(p.text for p in self.prompts)
        return compute_sha256(concatenated)

    def verify_all_integrity(self) -> tuple[bool, list[str]]:
        """Verify every prompt hash and aggregate. Returns (ok, list_of_errors)."""
        errors = []
        for p in self.prompts:
            if not p.verify_integrity():
                errors.append(
                    f"Prompt {p.index}: hash mismatch "
                    f"(stored={p.sha256[:16]}..., computed={compute_sha256(p.text)[:16]}...)"
                )
        expected_agg = self._compute_aggregate_hash()
        if self.aggregate_hash != expected_agg:
            errors.append(
                f"Aggregate hash mismatch "
                f"(stored={self.aggregate_hash[:16]}..., computed={expected_agg[:16]}...)"
            )
        return len(errors) == 0, errors
