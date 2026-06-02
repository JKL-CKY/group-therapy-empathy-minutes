import numpy as np
from typing import Dict, List, Tuple, Optional
import logging

logger = logging.getLogger(__name__)


class EmotionFusion:
    def __init__(self):
        self.emotion_weights = {
            "skin_conductance": 0.3,
            "hrv": 0.3,
            "voice_emotion": 0.4
        }

    def normalize_sc(self, sc_value: float) -> float:
        if sc_value is None:
            return 0.5
        sc_min, sc_max = 1.0, 20.0
        normalized = (sc_value - sc_min) / (sc_max - sc_min)
        return max(0, min(1, normalized))

    def normalize_hrv(self, hrv_value: float) -> float:
        if hrv_value is None:
            return 0.5
        hrv_min, hrv_max = 10.0, 100.0
        normalized = (hrv_value - hrv_min) / (hrv_max - hrv_min)
        return max(0, min(1, normalized))

    def get_arousal_from_physio(
        self,
        skin_conductance: Optional[float],
        hrv: Optional[float]
    ) -> float:
        sc_norm = self.normalize_sc(skin_conductance)
        hrv_norm = self.normalize_hrv(hrv)

        arousal = (
            sc_norm * self.emotion_weights["skin_conductance"] +
            (1 - hrv_norm) * self.emotion_weights["hrv"]
        )

        return arousal

    def get_valence_from_voice(self, voice_emotions: Dict[str, float]) -> float:
        if not voice_emotions:
            return 0.5

        positive_emotions = ["happy", "calm", "connected", "surprised"]
        negative_emotions = ["sad", "angry", "fearful", "disgust", "anxious"]

        positive_score = sum(voice_emotions.get(e, 0) for e in positive_emotions)
        negative_score = sum(voice_emotions.get(e, 0) for e in negative_emotions)

        total = positive_score + negative_score
        if total == 0:
            return 0.5

        valence = positive_score / total
        return valence

    def get_emotion_dimensions(
        self,
        skin_conductance: Optional[float],
        hrv: Optional[float],
        voice_emotions: Optional[Dict[str, float]]
    ) -> Tuple[float, float]:
        arousal = self.get_arousal_from_physio(skin_conductance, hrv)
        valence = self.get_valence_from_voice(voice_emotions or {})

        if voice_emotions:
            arousal = (
                arousal * (self.emotion_weights["skin_conductance"] + self.emotion_weights["hrv"]) +
                self._get_arousal_from_voice(voice_emotions) * self.emotion_weights["voice_emotion"]
            )

        return arousal, valence

    def _get_arousal_from_voice(self, voice_emotions: Dict[str, float]) -> float:
        high_arousal = ["angry", "fearful", "surprised", "anxious", "happy"]
        low_arousal = ["sad", "calm", "neutral"]

        high_score = sum(voice_emotions.get(e, 0) for e in high_arousal)
        low_score = sum(voice_emotions.get(e, 0) for e in low_arousal)

        total = high_score + low_score
        if total == 0:
            return 0.5

        return high_score / total

    def map_to_emotion_category(self, arousal: float, valence: float) -> Tuple[str, float]:
        emotion_map = [
            ("calm", 0.25, 0.75),
            ("happy", 0.75, 0.75),
            ("sad", 0.25, 0.25),
            ("angry", 0.75, 0.25),
            ("anxious", 0.85, 0.4),
            ("connected", 0.5, 0.85),
            ("neutral", 0.5, 0.5),
        ]

        distances = []
        for emotion, e_arousal, e_valence in emotion_map:
            dist = np.sqrt((arousal - e_arousal) ** 2 + (valence - e_valence) ** 2)
            distances.append((emotion, dist))

        distances.sort(key=lambda x: x[1])
        best_emotion, best_dist = distances[0]

        confidence = max(0, 1 - best_dist / np.sqrt(2))

        return best_emotion, confidence

    def calculate_emotion_score(self, emotion: str, confidence: float) -> float:
        emotion_values = {
            "happy": 0.9,
            "connected": 0.85,
            "calm": 0.8,
            "surprised": 0.7,
            "neutral": 0.5,
            "anxious": 0.3,
            "sad": 0.2,
            "fearful": 0.2,
            "angry": 0.15,
            "disgust": 0.1,
        }

        base_value = emotion_values.get(emotion, 0.5)
        return base_value * confidence

    async def fuse_emotion(
        self,
        skin_conductance: Optional[float],
        hrv: Optional[float],
        voice_emotions: Optional[Dict[str, float]]
    ) -> Dict[str, any]:
        arousal, valence = self.get_emotion_dimensions(skin_conductance, hrv, voice_emotions)
        emotion, confidence = self.map_to_emotion_category(arousal, valence)
        score = self.calculate_emotion_score(emotion, confidence)

        return {
            "arousal": arousal,
            "valence": valence,
            "emotion": emotion,
            "confidence": confidence,
            "score": score
        }


class GroupEmotionAggregator:
    @staticmethod
    def aggregate_member_emotions(member_data: List[Dict]) -> Dict[str, any]:
        if not member_data:
            return {
                "group_score": 0.5,
                "dominant_emotion": "neutral",
                "member_emotions": {},
                "emotion_distribution": {"neutral": 1.0}
            }

        total_score = 0
        emotion_counts = {}
        member_emotions = {}

        for member in member_data:
            score = member.get("emotion_score", 0.5)
            emotion = member.get("aggregated_emotion", "neutral")
            member_id = member.get("member_id", "unknown")

            total_score += score
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
            member_emotions[str(member_id)] = {
                "emotion": emotion,
                "score": score,
                "arousal": member.get("arousal", 0.5),
                "valence": member.get("valence", 0.5)
            }

        group_score = total_score / len(member_data)

        total_members = len(member_data)
        emotion_distribution = {
            e: c / total_members for e, c in emotion_counts.items()
        }

        dominant_emotion = max(emotion_counts.items(), key=lambda x: x[1])[0]

        return {
            "group_score": group_score,
            "dominant_emotion": dominant_emotion,
            "member_emotions": member_emotions,
            "emotion_distribution": emotion_distribution
        }

    @staticmethod
    def get_bloom_intensity(group_score: float) -> float:
        return max(0.2, min(1.0, group_score))
