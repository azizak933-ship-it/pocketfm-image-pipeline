"""
Prompt Validator — ensures generated prompts follow the Continuity Director V3 format.

Checks:
1. Character Anchor Declaration present ("In this scene:")
2. Correct suffix ("Photorealistic, ARRI Alexa, anamorphic lens, film grain, shallow DOF, cinematic grading")
3. No forbidden patterns (Midjourney flags, warm tone language, camera-facing eyelines)
4. No sheet contamination (old suffix patterns)
"""

import re
from dataclasses import dataclass

from utils.logger import setup_logger

log = setup_logger()

# The V3 locked suffix
REQUIRED_SUFFIX = "Photorealistic, ARRI Alexa, anamorphic lens, film grain, shallow DOF, cinematic grading"

# Old/wrong suffixes that indicate sheet contamination
CONTAMINATED_SUFFIXES = [
    "Highly cinematic, High Contrast, HDR",
    "Hyper Realistic, Vibrant Soft Lighting",
    "Arri ALEXA 35 8K",
    "Anamorphic prime lens",
]

# Forbidden patterns from CD V3 rules
FORBIDDEN_PATTERNS = [
    (r"--ar\s", "Midjourney --ar flag detected"),
    (r"--v\s", "Midjourney --v flag detected"),
    (r"--style\s", "Midjourney --style flag detected"),
    (r"--q\s", "Midjourney --q flag detected"),
    (
        r"looking (?:directly )?(?:at|into) the (?:camera|lens)",
        "Character looking into camera/lens",
    ),
    (r"eye contact with the (?:camera|viewer|lens)", "Eye contact with camera"),
    (
        r"warm (?:golden|amber|orange|yellow) (?:light|glow|tone|cast)",
        "Warm tone description",
    ),
    (r"colour? temperature", "Colour temperature language"),
]


@dataclass
class ValidationResult:
    is_valid: bool
    errors: list[str]
    warnings: list[str]


def validate_prompt(
    prompt_text: str, enforce_anchor: bool = True, enforce_suffix: bool = True
) -> ValidationResult:
    """Validate a single prompt against CD V3 rules."""
    errors = []
    warnings = []

    # Check Character Anchor Declaration
    if enforce_anchor:
        # Environment-only shots won't have characters, so check if it seems to have a character
        has_character_name = bool(re.search(r"[A-Z]{2,}\s+[A-Z]{2,}", prompt_text))
        has_anchor = (
            "In this scene:" in prompt_text or "in this scene:" in prompt_text.lower()
        )

        if has_character_name and not has_anchor:
            errors.append(
                "Missing Character Anchor Declaration. Character prompts must open with: "
                "'In this scene: the [description] is [CHARACTER NAME].'"
            )

    # Check correct suffix
    if enforce_suffix:
        # Normalize whitespace for comparison
        normalized = " ".join(prompt_text.split())
        if not normalized.rstrip(".").endswith(REQUIRED_SUFFIX.rstrip(".")):
            errors.append(
                f"Missing or incorrect suffix. Must end with: '{REQUIRED_SUFFIX}'"
            )

    # Check for sheet contamination (old suffix patterns)
    for old_pattern in CONTAMINATED_SUFFIXES:
        if old_pattern.lower() in prompt_text.lower():
            errors.append(
                f"Sheet contamination detected: found old suffix pattern '{old_pattern}'. "
                "Prompts must use V3 format only, not reference existing sheet prompts."
            )

    # Check forbidden patterns
    for pattern, message in FORBIDDEN_PATTERNS:
        if re.search(pattern, prompt_text, re.IGNORECASE):
            errors.append(f"Forbidden pattern: {message}")

    # Warnings (non-blocking)
    if len(prompt_text) < 100:
        warnings.append(
            "Prompt is very short (< 100 chars). CD prompts are typically detailed."
        )

    if len(prompt_text) > 2000:
        warnings.append(
            "Prompt is very long (> 2000 chars). Consider if this is a single prompt or multiple."
        )

    # Check for depth (foreground/midground/background)
    depth_terms = ["foreground", "midground", "background"]
    depth_count = sum(1 for term in depth_terms if term.lower() in prompt_text.lower())
    if depth_count == 0 and has_character_name if enforce_anchor else True:
        warnings.append(
            "No depth layers mentioned (foreground/midground/background). CD rules require depth in every shot."
        )

    return ValidationResult(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
    )


def validate_prompt_set(
    prompts: list[str], enforce_anchor: bool = True, enforce_suffix: bool = True
) -> ValidationResult:
    """Validate a set of prompts (all variants for a row)."""
    all_errors = []
    all_warnings = []

    for i, prompt in enumerate(prompts):
        result = validate_prompt(prompt, enforce_anchor, enforce_suffix)
        for err in result.errors:
            all_errors.append(f"Prompt {i + 1}: {err}")
        for warn in result.warnings:
            all_warnings.append(f"Prompt {i + 1}: {warn}")

    # Check shot variety (at least 2 different types)
    if len(prompts) >= 3:
        has_insert = any(
            "insert" in p.lower() or "close-up" in p.lower() or "detail" in p.lower()
            for p in prompts
        )
        has_wide = any(
            "wide" in p.lower() or "establishing" in p.lower() for p in prompts
        )
        has_environment = any(
            "no character" in p.lower()
            or "environment" in p.lower()
            or "location only" in p.lower()
            for p in prompts
        )

        if not (has_insert or has_wide or has_environment):
            all_warnings.append(
                "Limited shot variety detected. CD rules require a mix of isolation, insert, environment, and detail shots."
            )

    return ValidationResult(
        is_valid=len(all_errors) == 0,
        errors=all_errors,
        warnings=all_warnings,
    )


def log_validation_result(row_id: str, result: ValidationResult):
    """Log validation results with appropriate severity."""
    if result.is_valid:
        if result.warnings:
            log.info(
                f"  Row {row_id}: Prompts valid with {len(result.warnings)} warning(s)"
            )
            for w in result.warnings:
                log.warning(f"    {w}")
        else:
            log.info(f"  Row {row_id}: Prompts valid (all CD V3 checks passed)")
    else:
        log.error(
            f"  Row {row_id}: Prompt validation FAILED with {len(result.errors)} error(s)"
        )
        for e in result.errors:
            log.error(f"    {e}")
        for w in result.warnings:
            log.warning(f"    {w}")
