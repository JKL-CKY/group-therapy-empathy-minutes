import librosa
import numpy as np
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class VoiceEmotionAnalyzer:
    def __init__(self):
        self.emotion_labels = [
            "neutral", "happy", "sad", "angry", "fearful",
            "disgust", "surprised", "calm", "anxious", "connected"
        ]

    async def extract_features(self, audio_path: str) -> Dict[str, float]:
        try:
            y, sr = librosa.load(audio_path, sr=22050)

            features = {}

            mfccs = librosa.feature.mfcc(y=y, sr=sr, n_mfcc=40)
            mfcc_mean = np.mean(mfccs, axis=1)
            for i, val in enumerate(mfcc_mean):
                features[f'mfcc_{i}'] = float(val)

            pitches, magnitudes = librosa.piptrack(y=y, sr=sr)
            pitch_mean = np.mean(pitches[pitches > 0]) if np.any(pitches > 0) else 0
            features['pitch_mean'] = float(pitch_mean)
            features['pitch_std'] = float(np.std(pitches[pitches > 0])) if np.any(pitches > 0) else 0

            rms = librosa.feature.rms(y=y)
            features['rms_mean'] = float(np.mean(rms))
            features['rms_std'] = float(np.std(rms))

            zcr = librosa.feature.zero_crossing_rate(y)
            features['zcr_mean'] = float(np.mean(zcr))

            tempo, _ = librosa.beat.beat_track(y=y, sr=sr)
            features['tempo'] = float(tempo)

            spectral_centroid = librosa.feature.spectral_centroid(y=y, sr=sr)
            features['spectral_centroid_mean'] = float(np.mean(spectral_centroid))

            spectral_rolloff = librosa.feature.spectral_rolloff(y=y, sr=sr)
            features['spectral_rolloff_mean'] = float(np.mean(spectral_rolloff))

            mel_spec = librosa.feature.melspectrogram(y=y, sr=sr)
            features['mel_mean'] = float(np.mean(mel_spec))

            return features
        except Exception as e:
            logger.error(f"Error extracting voice features: {e}")
            return {}

    def analyze_emotion(self, features: Dict[str, float]) -> Dict[str, float]:
        emotions = {}

        rms = features.get('rms_mean', 0)
        pitch_std = features.get('pitch_std', 0)
        zcr = features.get('zcr_mean', 0)
        tempo = features.get('tempo', 120)
        pitch_mean = features.get('pitch_mean', 0)

        emotions['happy'] = max(0, min(1, (rms * 3 + pitch_std * 2 + tempo / 200) / 3))
        emotions['sad'] = max(0, min(1, (1 - rms * 2 + (1 - pitch_std)) / 2))
        emotions['angry'] = max(0, min(1, (rms * 4 + zcr * 3 + pitch_std * 2) / 4))
        emotions['anxious'] = max(0, min(1, (pitch_std * 3 + zcr * 2 + tempo / 150) / 3))
        emotions['calm'] = max(0, min(1, (1 - pitch_std + 1 - zcr + (1 - rms * 1.5)) / 3))
        emotions['fearful'] = max(0, min(1, (pitch_std * 2 + pitch_mean / 500 + zcr * 1.5) / 3))
        emotions['surprised'] = max(0, min(1, (pitch_std * 2.5 + rms * 1.5) / 3))
        emotions['neutral'] = max(0, min(1, (1 - abs(pitch_std - 0.3) - abs(rms - 0.2) - abs(zcr - 0.1)) / 2))
        emotions['disgust'] = max(0, min(1, (rms * 2 + zcr * 1.5) / 3))
        emotions['connected'] = max(0, min(1, (rms * 0.5 + (1 - pitch_std) + (1 - zcr)) / 3))

        total = sum(emotions.values())
        if total > 0:
            emotions = {k: v / total for k, v in emotions.items()}

        return emotions

    def get_dominant_emotion(self, emotions: Dict[str, float]) -> Tuple[str, float]:
        if not emotions:
            return "neutral", 0.5
        dominant = max(emotions.items(), key=lambda x: x[1])
        return dominant[0], dominant[1]

    async def analyze_audio_file(self, audio_path: str) -> Dict[str, any]:
        features = await self.extract_features(audio_path)
        if not features:
            return {"emotions": {"neutral": 1.0}, "dominant_emotion": "neutral", "confidence": 0.5}

        emotions = self.analyze_emotion(features)
        dominant, confidence = self.get_dominant_emotion(emotions)

        return {
            "features": features,
            "emotions": emotions,
            "dominant_emotion": dominant,
            "confidence": confidence
        }
