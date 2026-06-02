import os
import logging
from typing import List, Dict, Optional, Tuple
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)


class SpeakerIdentifier:
    def __init__(self):
        self.auth_token = os.getenv("PYANNOTE_AUTH_TOKEN")
        self.pipeline = None
        self._initialized = False

    async def initialize(self):
        if self._initialized:
            return
        try:
            from pyannote.audio import Pipeline
            self.pipeline = Pipeline.from_pretrained(
                "pyannote/speaker-diarization-3.1",
                use_auth_token=self.auth_token
            )
            self._initialized = True
            logger.info("Speaker diarization pipeline initialized")
        except Exception as e:
            logger.warning(f"Could not initialize pyannote pipeline: {e}")
            logger.info("Using fallback speaker identification")

    async def diarize(self, audio_path: str) -> List[Dict]:
        if not self.pipeline:
            await self.initialize()

        if self.pipeline:
            try:
                diarization = self.pipeline(audio_path)
                segments = []
                for turn, _, speaker in diarization.itertracks(yield_label=True):
                    segments.append({
                        "speaker_id": speaker,
                        "start_time": turn.start,
                        "end_time": turn.end
                    })
                return self._merge_consecutive_speakers(segments)
            except Exception as e:
                logger.error(f"Error in speaker diarization: {e}")

        return self._fallback_diarization(audio_path)

    def _merge_consecutive_speakers(self, segments: List[Dict]) -> List[Dict]:
        if not segments:
            return []

        merged = [segments[0]]
        for seg in segments[1:]:
            if seg["speaker_id"] == merged[-1]["speaker_id"]:
                merged[-1]["end_time"] = seg["end_time"]
            else:
                merged.append(seg)
        return merged

    def _fallback_diarization(self, audio_path: str) -> List[Dict]:
        import librosa
        try:
            y, sr = librosa.load(audio_path, sr=22050)
            duration = librosa.get_duration(y=y, sr=sr)

            segments = []
            num_segments = max(1, int(duration / 10))
            for i in range(num_segments):
                segments.append({
                    "speaker_id": f"SPEAKER_00",
                    "start_time": i * 10,
                    "end_time": min((i + 1) * 10, duration)
                })
            return segments
        except Exception as e:
            logger.error(f"Fallback diarization failed: {e}")
            return []

    def map_speakers_to_members(
        self,
        segments: List[Dict],
        members: List[Dict]
    ) -> List[Dict]:
        speaker_to_member = {}
        for i, member in enumerate(members):
            speaker_id = member.get("speaker_id", f"SPEAKER_{i:02d}")
            speaker_to_member[speaker_id] = member["id"]

        for seg in segments:
            seg["member_id"] = speaker_to_member.get(seg["speaker_id"])

        return segments

    def get_unique_speakers(self, segments: List[Dict]) -> List[str]:
        return list(set(seg["speaker_id"] for seg in segments))
