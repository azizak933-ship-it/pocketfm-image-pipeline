from pydantic import BaseModel, Field


class RowData(BaseModel):
    row_id: str
    row_index: int = Field(description="1-indexed row number in the sheet")
    data: dict[str, str] = Field(description="Column letter/name -> cell value")
    cd_comments: str = Field(
        default="", description="Continuity Director comments for this row"
    )

    def format_for_claude(self, template: str) -> str:
        """Format row data using the configured template."""
        result = template
        for col, val in self.data.items():
            result = result.replace(f"{{col_{col}}}", val)
        if "{row_data}" in result:
            formatted = "\n".join(f"{col}: {val}" for col, val in self.data.items())
            result = result.replace("{row_data}", formatted)
        if "{cd_comments}" in result:
            result = result.replace("{cd_comments}", self.cd_comments)
        return result

    def format_for_cd(self, character_bible: str = "") -> str:
        """Format row data specifically for the Continuity Director prompt generation.

        Includes subtitle, CD comments, and character bible — but NEVER existing prompts.
        """
        parts = []

        # Extract subtitle from input data (typically the first column or column A)
        subtitle = ""
        for col, val in self.data.items():
            if val and not val.startswith("http"):
                subtitle = val
                break

        parts.append(f'ROW {self.row_index}: "{subtitle}"')

        if self.cd_comments:
            parts.append(f"DIRECTOR'S NOTE: {self.cd_comments}")

        if character_bible:
            parts.append(f"\nCHARACTER BIBLE:\n{character_bible}")

        parts.append(
            "\nGenerate prompts for this row following the Nano Banana Pro formula exactly."
        )
        parts.append(
            "Do NOT reference any existing prompts. Use ONLY the system prompt rules and character bible."
        )

        return "\n".join(parts)
