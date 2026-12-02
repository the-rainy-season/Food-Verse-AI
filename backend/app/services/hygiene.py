
"""Restaurant hygiene analysis service using local Ollama vision."""

from fastapi import UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.models.history import AnalysisHistory
from app.schemas.hygiene import (
    HygieneAIOutput,
    HygieneAnalysisResponse,
    HygieneEvidence,
    HygieneEvidenceSummary,
    HygieneFrameResult,
    HygieneObservations,
    HygieneStatus,
)
from app.services.image_utils import validate_and_prepare_image
from app.services.ollama_service import OllamaService
from app.services.video_utils import validate_and_extract_video


HYGIENE_SYSTEM_INSTRUCTION = """
You are a cautious restaurant kitchen hygiene visual assessment assistant.

Analyze only evidence directly visible in the provided image.

Do not assume that an unobserved practice is being performed incorrectly.
Do not infer invisible actions, intentions, cleanliness, or compliance.

Return structured JSON matching the supplied schema.

Evidence meanings:
- observed: a positive hygiene practice is clearly visible.
- issue_detected: a specific hygiene concern is clearly visible.
- not_observable: the image does not provide sufficient evidence.

Be especially cautious with gloves, hair protection, food handling,
kitchen cleanliness, and cross-contamination prevention.

For positive_observations:
- Include concise descriptions of positive visual evidence.
- Mention only practices directly visible in the image.
- Do not leave the list empty when clear positive evidence exists.

For issues_detected:
- Describe the specific visible hygiene concern.
- Do not invent violations.

For recommendations:
- Give practical recommendations relevant to detected issues.
- If evidence is insufficient, recommend obtaining clearer visual evidence.
- Do not recommend corrective action for an unconfirmed violation.

For warnings:
- Mention limitations where evidence is insufficient.

Never claim legal or regulatory compliance based on an image.
"""


HYGIENE_PROMPT = """
Assess the visible hygiene conditions in this restaurant kitchen image.

Evaluate these five categories:

1. gloves_usage:
   Are food handlers visibly wearing appropriate gloves when handling food?

2. hair_protection:
   Are food handlers visibly wearing hairnets, caps, or suitable hair restraints?

3. food_handling:
   Are food handlers visibly using hygienic food preparation practices?

4. kitchen_cleanliness:
   Do visible preparation surfaces, utensils, and equipment appear clean?

5. cross_contamination_prevention:
   Is there visible evidence of appropriate separation of raw and ready-to-eat
   foods, or a clearly visible cross-contamination concern?

For each category, choose exactly one:
- observed
- issue_detected
- not_observable

Rules:
1. Use only directly visible evidence.
2. Do not treat missing visual evidence as proof of a violation.
3. Do not assume workers are unclean because gloves or hairnets are not visible.
4. Do not infer handwashing, sanitization, temperatures, or microbial safety.
5. Describe specific visible evidence.
6. Include positive observations where supported.
7. List issues only when a visible concern supports them.
8. Provide practical and relevant recommendations.
9. If evidence is insufficient, explicitly state this in warnings.
10. Explain the overall visual assessment without claiming official compliance.
11. Keep descriptions concise and factual.
12. Do not invent visual details.
"""


CATEGORY_WEIGHTS = {
    "gloves_usage": 20,
    "hair_protection": 20,
    "food_handling": 20,
    "kitchen_cleanliness": 20,
    "cross_contamination_prevention": 20,
}


CATEGORY_LABELS = {
    "gloves_usage": "Gloves usage",
    "hair_protection": "Hair protection",
    "food_handling": "Food handling",
    "kitchen_cleanliness": "Kitchen cleanliness",
    "cross_contamination_prevention": "Cross-contamination prevention",
}


# Minimum percentage of sampled frames that must show positive evidence.
MINIMUM_EVIDENCE_RATIO = 0.60


def calculate_hygiene_score(
    observations: HygieneObservations,
) -> tuple[float | None, HygieneStatus]:
    """Calculate a cautious hygiene score using observable evidence."""

    earned = 0
    maximum = 0
    observable_count = 0

    for category, weight in CATEGORY_WEIGHTS.items():
        evidence = getattr(observations, category)

        if evidence == HygieneEvidence.NOT_OBSERVABLE:
            continue

        observable_count += 1
        maximum += weight

        if evidence == HygieneEvidence.OBSERVED:
            earned += weight

    # Require at least three assessable categories.
    if maximum == 0 or observable_count < 3:
        return None, HygieneStatus.INCONCLUSIVE

    score = round((earned / maximum) * 100, 2)

    if score >= 90:
        status = HygieneStatus.EXCELLENT
    elif score >= 75:
        status = HygieneStatus.GOOD
    elif score >= 50:
        status = HygieneStatus.NEEDS_IMPROVEMENT
    else:
        status = HygieneStatus.POOR

    return score, status


class HygieneService:
    """Analyze kitchen hygiene from images and videos."""

    def __init__(
        self,
        ollama_service: OllamaService | None = None,
        settings: Settings | None = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.ollama_service = ollama_service or OllamaService(
            settings=self.settings
        )

    async def _analyze_frame(
        self,
        image_bytes: bytes,
    ) -> HygieneAIOutput:
        """Analyze one kitchen image or extracted video frame."""

        return await self.ollama_service.generate_structured_from_image(
            image_bytes=image_bytes,
            mime_type="image/jpeg",
            prompt=HYGIENE_PROMPT,
            response_schema=HygieneAIOutput,
            system_instruction=HYGIENE_SYSTEM_INSTRUCTION,
        )

    @staticmethod
    def _build_response(
        *,
        input_type: str,
        outputs: list[HygieneAIOutput],
        frame_results: list[HygieneFrameResult] | None = None,
        model_used: str,
    ) -> HygieneAnalysisResponse:
        """Combine observations and prepare the final response."""

        if not outputs:
            raise ValueError("No hygiene analysis results were provided.")

        combined = {}
        evidence_summary = {}
        aggregation_warnings = []

        total_frames = len(outputs)

        minimum_observed_frames = max(
            1,
            int(total_frames * MINIMUM_EVIDENCE_RATIO)
            + (
                1
                if total_frames * MINIMUM_EVIDENCE_RATIO
                != int(total_frames * MINIMUM_EVIDENCE_RATIO)
                else 0
            ),
        )

        # Aggregate evidence for each hygiene category.
        for category in CATEGORY_WEIGHTS:
            values = [
                getattr(output.observations, category)
                for output in outputs
            ]

            observed_count = values.count(HygieneEvidence.OBSERVED)
            issue_count = values.count(HygieneEvidence.ISSUE_DETECTED)
            unobservable_count = values.count(
                HygieneEvidence.NOT_OBSERVABLE
            )

            evidence_summary[category] = HygieneEvidenceSummary(
                observed_frames=observed_count,
                issue_frames=issue_count,
                unobservable_frames=unobservable_count,
                total_frames=total_frames,
            )

            # A clearly detected issue takes priority.
            if issue_count > 0:
                combined[category] = HygieneEvidence.ISSUE_DETECTED

            # Require sufficient positive evidence.
            elif observed_count >= minimum_observed_frames:
                combined[category] = HygieneEvidence.OBSERVED

            # Insufficient evidence must not be treated as positive.
            else:
                combined[category] = HygieneEvidence.NOT_OBSERVABLE

                aggregation_warnings.append(
                    f"{CATEGORY_LABELS[category]}: Positive evidence "
                    f"was found in {observed_count} of {total_frames} "
                    "sampled frames. There is insufficient evidence "
                    "to confirm this category as consistently observed."
                )

        observations = HygieneObservations(**combined)

        score, status = calculate_hygiene_score(observations)

        # Collect model-generated descriptions.
        positives = list(dict.fromkeys(
            item
            for output in outputs
            for item in output.positive_observations
        ))

        issues = list(dict.fromkeys(
            item
            for output in outputs
            for item in output.issues_detected
        ))

        recommendations = list(dict.fromkeys(
            item
            for output in outputs
            for item in output.recommendations
        ))

        warnings = list(dict.fromkeys(
            item
            for output in outputs
            for item in output.warnings
        ))

        # Remove model-generated positive descriptions for categories
        # that have been classified as issue_detected or not_observable.
        #
        # Category-level model descriptions are not always identifiable
        # reliably from free-text, so generated aggregate descriptions
        # below are the authoritative category-level reporting.
        for category, summary in evidence_summary.items():
            label = CATEGORY_LABELS[category]
            final_status = combined[category]

            if final_status == HygieneEvidence.OBSERVED:
                positives.append(
                    f"{label}: Positive visual evidence was observed "
                    f"in {summary.observed_frames} of "
                    f"{summary.total_frames} sampled frames."
                )

            elif final_status == HygieneEvidence.ISSUE_DETECTED:
                # Do not generate a positive description for this category.
                issue_text = (
                    f"{label}: A potential hygiene concern was "
                    f"identified in {summary.issue_frames} of "
                    f"{summary.total_frames} sampled frames. "
                    "Review the corresponding frames for details."
                )

                issues.append(issue_text)

                recommendations.append(
                    f"Review the flagged {label.lower()} observations "
                    "and address the specific visible concern."
                )

            elif final_status == HygieneEvidence.NOT_OBSERVABLE:
                recommendations.append(
                    f"{label}: Obtain clearer or additional visual "
                    "evidence to assess this category."
                )

        if status == HygieneStatus.INCONCLUSIVE:
            warnings.append(
                "Insufficient visible evidence across at least three "
                "categories to calculate an overall hygiene score."
            )

        warnings.extend(aggregation_warnings)

        # Rebuild frame-level issue descriptions when the model detected
        # an issue but returned no explanation for that frame.
        if frame_results:
            corrected_frame_results = []

            for frame in frame_results:
                frame_issues = list(frame.issues_detected)

                for category in CATEGORY_WEIGHTS:
                    frame_evidence = getattr(
                        frame.observations,
                        category,
                    )

                    if frame_evidence == HygieneEvidence.ISSUE_DETECTED:
                        label = CATEGORY_LABELS[category]

                        fallback_issue = (
                            f"{label}: Potential hygiene concern detected. "
                            "Manual review of this frame is required."
                        )

                        if not frame_issues:
                            frame_issues.append(fallback_issue)

                corrected_frame_results.append(
                    HygieneFrameResult(
                        timestamp_seconds=frame.timestamp_seconds,
                        observations=frame.observations,
                        issues_detected=list(dict.fromkeys(frame_issues)),
                        positive_observations=frame.positive_observations,
                    )
                )

            frame_results = corrected_frame_results

        explanation = (
            f"Analyzed {total_frames} image frame(s). "
            f"The visual hygiene assessment is {status.value}. "
            "This result reflects only the visible evidence."
        )

        return HygieneAnalysisResponse(
            input_type=input_type,
            hygiene_score=score,
            hygiene_status=status,
            observations=observations,
            evidence_summary=evidence_summary,
            positive_observations=list(dict.fromkeys(positives)),
            issues_detected=list(dict.fromkeys(issues)),
            recommendations=list(dict.fromkeys(recommendations)),
            warnings=list(dict.fromkeys(warnings)),
            explanation=explanation,
            frame_results=frame_results or [],
            frames_analyzed=total_frames,
            model_used=model_used,
        )

    async def analyze_image(
        self,
        *,
        file: UploadFile,
        db: AsyncSession | None = None,
    ) -> HygieneAnalysisResponse:
        """Analyze a single restaurant kitchen image."""

        prepared = await validate_and_prepare_image(
            file=file,
            max_size_mb=self.settings.max_image_size_mb,
        )

        output = await self._analyze_frame(prepared.data)

        response = self._build_response(
            input_type="image",
            outputs=[output],
            model_used=self.settings.ollama_vision_model,
        )

        await self._save_history(
            response=response,
            filename=prepared.filename,
            db=db,
        )

        return response

    async def analyze_video(
        self,
        *,
        file: UploadFile,
        db: AsyncSession | None = None,
    ) -> HygieneAnalysisResponse:
        """Analyze a video using sequential frame extraction and inference."""

        prepared = await validate_and_extract_video(file)

        outputs = []
        frame_results = []

        for frame in prepared.frames:
            output = await self._analyze_frame(frame.image_bytes)
            outputs.append(output)

            # Build a frame result with a fallback description for
            # detected issues when Ollama returns an empty issue list.
            frame_issues = list(output.issues_detected)

            for category in CATEGORY_WEIGHTS:
                if (
                    getattr(output.observations, category)
                    == HygieneEvidence.ISSUE_DETECTED
                    and not frame_issues
                ):
                    frame_issues.append(
                        f"{CATEGORY_LABELS[category]}: Potential hygiene "
                        "concern detected. Manual review of this frame "
                        "is required."
                    )

            frame_results.append(
                HygieneFrameResult(
                    timestamp_seconds=frame.timestamp_seconds,
                    observations=output.observations,
                    issues_detected=list(dict.fromkeys(frame_issues)),
                    positive_observations=output.positive_observations,
                )
            )

        response = self._build_response(
            input_type="video",
            outputs=outputs,
            frame_results=frame_results,
            model_used=self.settings.ollama_vision_model,
        )

        response.explanation = (
            f"Analyzed {len(outputs)} frames from a "
            f"{prepared.duration_seconds}-second video. "
            "The assessment is based only on sampled frames. "
            "Actions between sampled frames may not have been captured."
        )

        await self._save_history(
            response=response,
            filename=prepared.filename,
            db=db,
        )

        return response

    async def _save_history(
        self,
        response: HygieneAnalysisResponse,
        filename: str,
        db: AsyncSession | None,
    ) -> None:
        """Persist the analysis result and its generated ID."""

        if db is None:
            return

        record = AnalysisHistory(
            module="hygiene",
            title=f"Kitchen hygiene - {response.input_type}",
            input_type=response.input_type,
            filename=filename,
            summary=response.explanation,
            result_json="",
        )

        db.add(record)

        # Generate the database ID before serializing the response.
        await db.flush()

        response.analysis_id = record.id
        record.result_json = response.model_dump_json()

        await db.commit()
        await db.refresh(record)
