"""
Voice feature extraction module - MFCC, spectral features, voice fingerprinting.
语音特征提取模块 - MFCC、频谱特征、声纹提取
"""

import math
import struct
import hashlib
import json
import os
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime

from .audio import AudioSample, AudioProcessor, AudioFormat


@dataclass
class VoiceFingerprint:
    """Voice fingerprint (voiceprint) extracted from audio."""
    id: str = ""
    name: str = ""
    mfcc_mean: List[float] = field(default_factory=list)
    mfcc_std: List[float] = field(default_factory=list)
    spectral_centroid_mean: float = 0.0
    spectral_rolloff_mean: float = 0.0
    zero_crossing_rate: float = 0.0
    rms_energy: float = 0.0
    pitch_mean: float = 0.0
    pitch_std: float = 0.0
    duration: float = 0.0
    sample_rate: int = 16000
    created_at: str = ""
    audio_hash: str = ""
    metadata: Dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> 'VoiceFingerprint':
        return cls(**{k: v for k, v in data.items() if k in cls.__dataclass_fields__})


@dataclass
class FeatureConfig:
    """Configuration for feature extraction."""
    num_mfcc: int = 13
    fft_size: int = 512
    mel_filters: int = 26
    pre_emphasis: float = 0.97
    frame_length_ms: float = 25.0
    frame_step_ms: float = 10.0
    low_freq: float = 0.0
    high_freq: float = 8000.0


class MFCCExtractor:
    """MFCC (Mel-Frequency Cepstral Coefficients) extractor."""

    def __init__(self, config: Optional[FeatureConfig] = None):
        self.config = config or FeatureConfig()

    def extract(self, audio: AudioSample) -> Tuple[List[List[float]], List[List[float]]]:
        """
        Extract MFCC features from audio.
        Returns (mfcc_frames, mel_frames).
        """
        # Pre-emphasis
        emphasized = self._pre_emphasis(audio.samples)

        # Framing
        frame_length = int(self.config.frame_length_ms / 1000.0 * audio.sample_rate)
        frame_step = int(self.config.frame_step_ms / 1000.0 * audio.sample_rate)
        frames = self._frame(emphasized, frame_length, frame_step)

        # Windowing (Hamming)
        windowed = self._apply_hamming(frames, frame_length)

        # FFT
        fft_results = self._fft(windowed, self.config.fft_size)

        # Mel filterbank
        mel_energies = self._mel_filterbank(fft_results, audio.sample_rate)

        # Log
        log_mel = [[math.log(max(e, 1e-10)) for e in frame] for frame in mel_energies]

        # DCT (MFCC)
        mfcc = self._dct(log_mel, self.config.num_mfcc)

        return mfcc, log_mel

    def _pre_emphasis(self, samples: List[float]) -> List[float]:
        """Apply pre-emphasis filter."""
        if not samples:
            return []
        return [samples[0] * (1 - self.config.pre_emphasis)] + \
               [samples[i] - self.config.pre_emphasis * samples[i - 1]
                for i in range(1, len(samples))]

    def _frame(self, samples: List[float], frame_length: int, frame_step: int) -> List[List[float]]:
        """Split signal into overlapping frames."""
        frames = []
        for i in range(0, len(samples) - frame_length + 1, frame_step):
            frame = samples[i:i + frame_length]
            frames.append(frame)
        return frames

    def _apply_hamming(self, frames: List[List[float]], frame_length: int) -> List[List[float]]:
        """Apply Hamming window to frames."""
        window = [0.54 - 0.46 * math.cos(2 * math.pi * n / (frame_length - 1))
                  for n in range(frame_length)]
        return [[s * w for s, w in zip(frame, window)] for frame in frames]

    def _fft(self, frames: List[List[float]], fft_size: int) -> List[List[float]]:
        """Compute magnitude spectrum using DFT."""
        results = []
        for frame in frames:
            # Zero-pad
            padded = frame + [0.0] * (fft_size - len(frame))
            spectrum = []
            for k in range(fft_size // 2 + 1):
                real = sum(padded[n] * math.cos(2 * math.pi * k * n / fft_size)
                          for n in range(fft_size))
                imag = sum(-padded[n] * math.sin(2 * math.pi * k * n / fft_size)
                          for n in range(fft_size))
                magnitude = math.sqrt(real * real + imag * imag)
                spectrum.append(magnitude)
            results.append(spectrum)
        return results

    def _mel_filterbank(self, spectra: List[List[float]], sample_rate: int) -> List[List[float]]:
        """Apply Mel filterbank to spectra."""
        num_filters = self.config.mel_filters
        fft_size = len(spectra[0]) if spectra else 512
        low_mel = self._hz_to_mel(self.config.low_freq)
        high_mel = self._hz_to_mel(min(self.config.high_freq, sample_rate / 2))

        mel_points = [low_mel + (high_mel - low_mel) * i / (num_filters + 1)
                      for i in range(num_filters + 2)]
        hz_points = [self._mel_to_hz(m) for m in mel_points]
        bin_points = [int(math.floor((fft_size + 1) * h / sample_rate))
                      for h in hz_points]

        results = []

        for spectrum in spectra:
            filtered = []
            for i in range(num_filters):
                energy = 0.0
                for j in range(bin_points[i], bin_points[i + 1]):
                    if j < len(spectrum):
                        if bin_points[i + 1] != bin_points[i]:
                            energy += spectrum[j] * (j - bin_points[i]) / (bin_points[i + 1] - bin_points[i])
                for j in range(bin_points[i + 1], bin_points[i + 2]):
                    if j < len(spectrum):
                        if bin_points[i + 2] != bin_points[i + 1]:
                            energy += spectrum[j] * (bin_points[i + 2] - j) / (bin_points[i + 2] - bin_points[i + 1])
                filtered.append(max(energy, 1e-10))
            results.append(filtered)

        return results

    def _dct(self, frames: List[List[float]], num_coeffs: int) -> List[List[float]]:
        """Compute DCT-II to get MFCC coefficients."""
        results = []
        for frame in frames:
            coeffs = []
            for k in range(num_coeffs):
                val = sum(frame[n] * math.cos(math.pi * k * (2 * n + 1) / (2 * len(frame)))
                         for n in range(len(frame)))
                val *= math.sqrt(2.0 / len(frame))
                coeffs.append(val)
            results.append(coeffs)
        return results

    @staticmethod
    def _hz_to_mel(hz: float) -> float:
        return 2595 * math.log10(1 + hz / 700.0)

    @staticmethod
    def _mel_to_hz(mel: float) -> float:
        return 700 * (10 ** (mel / 2595.0) - 1)


class SpectralAnalyzer:
    """Spectral feature analysis."""

    @staticmethod
    def spectral_centroid(spectrum: List[float], sample_rate: int, fft_size: int) -> float:
        """Compute spectral centroid (brightness)."""
        if not spectrum or sum(spectrum) == 0:
            return 0.0

        n = len(spectrum)
        freqs = [k * sample_rate / fft_size for k in range(n)]
        weighted_sum = sum(f * m for f, m in zip(freqs, spectrum))
        total = sum(spectrum)
        return weighted_sum / total if total > 0 else 0.0

    @staticmethod
    def spectral_rolloff(spectrum: List[float], sample_rate: int, fft_size: int,
                         threshold: float = 0.85) -> float:
        """Compute spectral rolloff frequency."""
        if not spectrum:
            return 0.0

        total_energy = sum(s * s for s in spectrum)
        if total_energy == 0:
            return 0.0

        n = len(spectrum)
        cumulative = 0.0
        for i in range(n):
            cumulative += spectrum[i] * spectrum[i]
            if cumulative >= threshold * total_energy:
                return i * sample_rate / fft_size
        return sample_rate / 2

    @staticmethod
    def spectral_bandwidth(spectrum: List[float], sample_rate: int, fft_size: int) -> float:
        """Compute spectral bandwidth."""
        centroid = SpectralAnalyzer.spectral_centroid(spectrum, sample_rate, fft_size)
        if not spectrum or sum(spectrum) == 0:
            return 0.0

        freqs = [k * sample_rate / fft_size for k in range(len(spectrum))]
        total = sum(spectrum)
        if total == 0:
            return 0.0

        weighted_var = sum(spectrum[i] * (freqs[i] - centroid) ** 2
                          for i in range(len(spectrum)))
        return math.sqrt(weighted_var / total)

    @staticmethod
    def spectral_flatness(spectrum: List[float]) -> float:
        """Compute spectral flatness (geometric mean / arithmetic mean)."""
        if not spectrum:
            return 0.0

        positive = [max(s, 1e-10) for s in spectrum if s > 0]
        if not positive:
            return 0.0

        log_sum = sum(math.log(s) for s in positive)
        geo_mean = math.exp(log_sum / len(positive))
        arith_mean = sum(positive) / len(positive)

        return geo_mean / arith_mean if arith_mean > 0 else 0.0


class PitchDetector:
    """Simple pitch detection using autocorrelation."""

    @staticmethod
    def detect(audio: AudioSample, min_freq: float = 80.0, max_freq: float = 400.0) -> Tuple[float, float]:
        """
        Detect fundamental frequency (pitch) using autocorrelation.
        Returns (mean_pitch_hz, pitch_std_hz).
        """
        min_lag = int(audio.sample_rate / max_freq)
        max_lag = int(audio.sample_rate / min_freq)

        frame_size = int(0.03 * audio.sample_rate)  # 30ms frames
        pitches = []

        for i in range(0, len(audio.samples) - frame_size, frame_size):
            frame = audio.samples[i:i + frame_size]
            pitch = PitchDetector._autocorrelation_pitch(frame, audio.sample_rate, min_lag, max_lag)
            if pitch > 0:
                pitches.append(pitch)

        if not pitches:
            return 0.0, 0.0

        mean_pitch = sum(pitches) / len(pitches)
        variance = sum((p - mean_pitch) ** 2 for p in pitches) / len(pitches)
        std_pitch = math.sqrt(variance)

        return mean_pitch, std_pitch

    @staticmethod
    def _autocorrelation_pitch(frame: List[float], sample_rate: int,
                                min_lag: int, max_lag: int) -> float:
        """Find pitch using autocorrelation."""
        if len(frame) < max_lag:
            return 0.0

        # Compute autocorrelation
        best_lag = 0
        best_corr = 0.0

        for lag in range(min_lag, min(max_lag, len(frame) // 2)):
            corr = sum(frame[i] * frame[i + lag] for i in range(len(frame) - lag))
            corr /= (len(frame) - lag)

            if corr > best_corr:
                best_corr = corr
                best_lag = lag

        # Threshold to avoid noise
        if best_corr < 0.1:
            return 0.0

        return sample_rate / best_lag if best_lag > 0 else 0.0


class VoiceFeatureExtractor:
    """Main feature extraction pipeline."""

    def __init__(self, config: Optional[FeatureConfig] = None):
        self.config = config or FeatureConfig()
        self.mfcc_extractor = MFCCExtractor(config)
        self.spectral_analyzer = SpectralAnalyzer()
        self.pitch_detector = PitchDetector()

    def extract_fingerprint(self, audio: AudioSample, name: str = "",
                            metadata: Optional[Dict] = None) -> VoiceFingerprint:
        """Extract a complete voice fingerprint from audio."""
        # Resample to standard rate
        if audio.sample_rate != 16000:
            audio = AudioProcessor.resample(audio, 16000)

        # Trim silence
        audio = AudioProcessor.trim_silence(audio, threshold=0.01)

        if len(audio.samples) < 1600:  # At least 100ms
            raise ValueError("Audio too short for voice fingerprinting (minimum 100ms)")

        # Extract MFCC
        mfcc, _ = self.mfcc_extractor.extract(audio)

        # Compute MFCC statistics
        if mfcc:
            num_coeffs = len(mfcc[0])
            means = []
            stds = []
            for c in range(num_coeffs):
                values = [frame[c] for frame in mfcc]
                mean = sum(values) / len(values)
                variance = sum((v - mean) ** 2 for v in values) / len(values)
                std = math.sqrt(variance)
                means.append(round(mean, 6))
                stds.append(round(std, 6))
        else:
            means = []
            stds = []

        # Compute spectral features
        frame_length = int(self.config.frame_length_ms / 1000.0 * audio.sample_rate)
        frame_step = int(self.config.frame_step_ms / 1000.0 * audio.sample_rate)

        centroids = []
        rolloffs = []
        for i in range(0, len(audio.samples) - frame_length + 1, frame_step):
            frame = audio.samples[i:i + frame_length]
            # Simple magnitude spectrum
            spectrum = [abs(s) for s in frame[:self.config.fft_size // 2 + 1]]
            centroids.append(self.spectral_analyzer.spectral_centroid(
                spectrum, audio.sample_rate, self.config.fft_size))
            rolloffs.append(self.spectral_analyzer.spectral_rolloff(
                spectrum, audio.sample_rate, self.config.fft_size))

        centroid_mean = sum(centroids) / len(centroids) if centroids else 0.0
        rolloff_mean = sum(rolloffs) / len(rolloffs) if rolloffs else 0.0

        # Pitch
        pitch_mean, pitch_std = self.pitch_detector.detect(audio)

        # RMS energy
        rms = AudioProcessor.compute_rms(audio)

        # Zero crossing rate
        zcr = AudioProcessor.compute_zero_crossing_rate(audio)

        # Audio hash
        audio_hash = hashlib.sha256(
            json.dumps(means[:5] + [round(rms, 4)]).encode()
        ).hexdigest()[:16]

        # Generate ID
        fp_id = hashlib.md5(
            (name + audio_hash + datetime.now().isoformat()).encode()
        ).hexdigest()[:12]

        return VoiceFingerprint(
            id=fp_id,
            name=name or f"voice_{fp_id}",
            mfcc_mean=means,
            mfcc_std=stds,
            spectral_centroid_mean=round(centroid_mean, 2),
            spectral_rolloff_mean=round(rolloff_mean, 2),
            zero_crossing_rate=round(zcr, 6),
            rms_energy=round(rms, 6),
            pitch_mean=round(pitch_mean, 2),
            pitch_std=round(pitch_std, 2),
            duration=round(audio.duration, 3),
            sample_rate=audio.sample_rate,
            created_at=datetime.now().isoformat(),
            audio_hash=audio_hash,
            metadata=metadata or {}
        )


class VoiceComparator:
    """Compare voice fingerprints for similarity."""

    @staticmethod
    def cosine_similarity(a: List[float], b: List[float]) -> float:
        """Compute cosine similarity between two vectors."""
        if len(a) != len(b) or not a:
            return 0.0

        dot = sum(x * y for x, y in zip(a, b))
        norm_a = math.sqrt(sum(x * x for x in a))
        norm_b = math.sqrt(sum(y * y for y in b))

        if norm_a == 0 or norm_b == 0:
            return 0.0

        return dot / (norm_a * norm_b)

    @staticmethod
    def euclidean_distance(a: List[float], b: List[float]) -> float:
        """Compute Euclidean distance between two vectors."""
        if len(a) != len(b):
            return float('inf')
        return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))

    @staticmethod
    def compare(fp1: VoiceFingerprint, fp2: VoiceFingerprint) -> Dict[str, float]:
        """
        Compare two voice fingerprints and return similarity scores.
        Returns dict with 'overall_score' (0-1), 'mfcc_similarity', 'pitch_similarity', etc.
        """
        # MFCC similarity
        mfcc_sim = VoiceComparator.cosine_similarity(fp1.mfcc_mean, fp2.mfcc_mean)

        # MFCC std similarity
        mfcc_std_sim = VoiceComparator.cosine_similarity(fp1.mfcc_std, fp2.mfcc_std) if fp1.mfcc_std and fp2.mfcc_std else 0.0

        # Pitch similarity (inverse of normalized distance)
        if fp1.pitch_mean > 0 and fp2.pitch_mean > 0:
            pitch_diff = abs(fp1.pitch_mean - fp2.pitch_mean)
            pitch_sim = max(0, 1.0 - pitch_diff / 200.0)
        else:
            pitch_sim = 0.0

        # Spectral centroid similarity
        if fp1.spectral_centroid_mean > 0 and fp2.spectral_centroid_mean > 0:
            centroid_diff = abs(fp1.spectral_centroid_mean - fp2.spectral_centroid_mean)
            centroid_sim = max(0, 1.0 - centroid_diff / 2000.0)
        else:
            centroid_sim = 0.0

        # ZCR similarity
        zcr_diff = abs(fp1.zero_crossing_rate - fp2.zero_crossing_rate)
        zcr_sim = max(0, 1.0 - zcr_diff / 0.2)

        # RMS similarity
        rms_diff = abs(fp1.rms_energy - fp2.rms_energy)
        rms_sim = max(0, 1.0 - rms_diff / 0.5)

        # Weighted overall score
        overall = (
            mfcc_sim * 0.35 +
            mfcc_std_sim * 0.15 +
            pitch_sim * 0.25 +
            centroid_sim * 0.10 +
            zcr_sim * 0.08 +
            rms_sim * 0.07
        )

        return {
            'overall_score': round(overall, 4),
            'mfcc_similarity': round(mfcc_sim, 4),
            'mfcc_std_similarity': round(mfcc_std_sim, 4),
            'pitch_similarity': round(pitch_sim, 4),
            'spectral_similarity': round(centroid_sim, 4),
            'zcr_similarity': round(zcr_sim, 4),
            'rms_similarity': round(rms_sim, 4),
            'is_same_speaker': overall >= 0.65
        }
