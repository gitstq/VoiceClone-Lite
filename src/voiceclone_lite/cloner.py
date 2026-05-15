"""
Voice cloning engine - core synthesis and transformation pipeline.
语音克隆引擎 - 核心合成与变换管道
"""

import math
import os
import json
from typing import List, Optional, Dict, Tuple
from dataclasses import dataclass, field, asdict
from enum import Enum

from .audio import (
    AudioSample, AudioProcessor, WAVReader, WAVWriter, AudioFormat
)
from .features import (
    VoiceFingerprint, VoiceFeatureExtractor, VoiceComparator, FeatureConfig
)


class CloneMethod(Enum):
    """Voice cloning methods."""
    PITCH_SHIFT = "pitch_shift"
    FORMANT_SHIFT = "formant_shift"
    SPECTRAL_MORPH = "spectral_morph"
    HYBRID = "hybrid"


@dataclass
class CloneConfig:
    """Configuration for voice cloning."""
    method: CloneMethod = CloneMethod.HYBRID
    pitch_adjustment: float = 0.0  # semitones
    speed_adjustment: float = 1.0  # factor
    volume_adjustment: float = 0.0  # dB
    formant_shift: float = 0.0  # semitones
    blend_factor: float = 0.5  # 0-1, how much to morph toward target
    fade_ms: float = 10.0  # crossfade duration
    normalize: bool = True
    trim_silence: bool = True


@dataclass
class CloneResult:
    """Result of a voice cloning operation."""
    success: bool
    output_path: str = ""
    source_fingerprint: Optional[VoiceFingerprint] = None
    target_fingerprint: Optional[VoiceFingerprint] = None
    similarity_score: float = 0.0
    config: CloneConfig = field(default_factory=CloneConfig)
    duration: float = 0.0
    error: str = ""

    def to_dict(self) -> dict:
        d = asdict(self)
        d['config'] = asdict(self.config)
        d['config']['method'] = self.config.method.value
        return d


class VoiceCloner:
    """Core voice cloning engine."""

    def __init__(self, config: Optional[CloneConfig] = None):
        self.config = config or CloneConfig()
        self.feature_extractor = VoiceFeatureExtractor()
        self.comparator = VoiceComparator()

    def clone_voice(self, source_audio: AudioSample,
                    target_fingerprint: VoiceFingerprint,
                    output_path: str,
                    config: Optional[CloneConfig] = None) -> CloneResult:
        """
        Clone voice: transform source_audio to match target voice characteristics.
        """
        cfg = config or self.config

        try:
            # Step 1: Extract source features
            source_fp = self.feature_extractor.extract_fingerprint(
                source_audio, name="source_temp"
            )

            # Step 2: Compute transformation parameters
            transform = self._compute_transform(source_fp, target_fingerprint, cfg)

            # Step 3: Apply transformations
            result_audio = self._apply_transformations(source_audio, transform, cfg)

            # Step 4: Post-processing
            if cfg.trim_silence:
                result_audio = AudioProcessor.trim_silence(result_audio)

            if cfg.normalize:
                result_audio = AudioProcessor.normalize(result_audio, -3.0)

            result_audio = AudioProcessor.fade_in(result_audio, cfg.fade_ms)
            result_audio = AudioProcessor.fade_out(result_audio, cfg.fade_ms)

            # Step 5: Write output
            WAVWriter.write(result_audio, output_path)

            # Step 6: Verify result
            result_fp = self.feature_extractor.extract_fingerprint(
                result_audio, name="clone_result"
            )
            similarity = self.comparator.compare(source_fp, result_fp)

            return CloneResult(
                success=True,
                output_path=output_path,
                source_fingerprint=source_fp,
                target_fingerprint=target_fingerprint,
                similarity_score=similarity['overall_score'],
                config=cfg,
                duration=result_audio.duration
            )

        except Exception as e:
            return CloneResult(
                success=False,
                error=str(e),
                config=cfg
            )

    def _compute_transform(self, source: VoiceFingerprint,
                           target: VoiceFingerprint,
                           config: CloneConfig) -> Dict:
        """Compute transformation parameters from source to target."""
        transform = {}

        # Pitch transformation
        if config.method in (CloneMethod.PITCH_SHIFT, CloneMethod.HYBRID):
            if source.pitch_mean > 0 and target.pitch_mean > 0:
                ratio = target.pitch_mean / source.pitch_mean
                semitones = 12 * math.log2(ratio) if ratio > 0 else 0
                transform['pitch_semitones'] = semitones + config.pitch_adjustment
            else:
                transform['pitch_semitones'] = config.pitch_adjustment
        else:
            transform['pitch_semitones'] = config.pitch_adjustment

        # Formant transformation (approximated via spectral centroid)
        if config.method in (CloneMethod.FORMANT_SHIFT, CloneMethod.HYBRID):
            if source.spectral_centroid_mean > 0 and target.spectral_centroid_mean > 0:
                ratio = target.spectral_centroid_mean / source.spectral_centroid_mean
                formant_st = 12 * math.log2(ratio) if ratio > 0 else 0
                transform['formant_semitones'] = formant_st + config.formant_shift
            else:
                transform['formant_semitones'] = config.formant_shift
        else:
            transform['formant_semitones'] = config.formant_shift

        # Speed adjustment
        transform['speed_factor'] = config.speed_adjustment

        # Volume adjustment
        if source.rms_energy > 0 and target.rms_energy > 0:
            rms_ratio = target.rms_energy / source.rms_energy
            db_diff = 20 * math.log10(rms_ratio) if rms_ratio > 0 else 0
            transform['volume_db'] = db_diff + config.volume_adjustment
        else:
            transform['volume_db'] = config.volume_adjustment

        # Spectral morph blend factor
        transform['blend_factor'] = config.blend_factor

        return transform

    def _apply_transformations(self, audio: AudioSample,
                                transform: Dict,
                                config: CloneConfig) -> AudioSample:
        """Apply computed transformations to audio."""
        result = audio

        # Apply pitch shift
        pitch_st = transform.get('pitch_semitones', 0)
        if pitch_st != 0:
            result = AudioProcessor.adjust_pitch(result, pitch_st)

        # Apply formant shift (via additional pitch manipulation)
        formant_st = transform.get('formant_semitones', 0)
        if formant_st != 0 and config.method in (CloneMethod.FORMANT_SHIFT, CloneMethod.HYBRID):
            # Formant shift: shift pitch back by formant amount then apply formant
            # This is a simplified approximation
            if config.method == CloneMethod.HYBRID:
                # Partial formant correction
                partial_formant = formant_st * 0.3
                result = AudioProcessor.adjust_pitch(result, -partial_formant)

        # Apply speed adjustment
        speed = transform.get('speed_factor', 1.0)
        if speed != 1.0:
            result = AudioProcessor.adjust_speed(result, speed)

        # Apply volume adjustment
        vol_db = transform.get('volume_db', 0)
        if vol_db != 0:
            result = AudioProcessor.adjust_volume(result, vol_db)

        return result

    def batch_clone(self, source_files: List[str], target_fingerprint: VoiceFingerprint,
                    output_dir: str, config: Optional[CloneConfig] = None) -> List[CloneResult]:
        """Batch clone multiple audio files."""
        os.makedirs(output_dir, exist_ok=True)
        results = []

        for i, src_path in enumerate(source_files):
            ext = os.path.splitext(src_path)[1]
            output_path = os.path.join(output_dir, f"clone_{i:04d}{ext}")

            try:
                audio = WAVReader.read(src_path)
                result = self.clone_voice(audio, target_fingerprint, output_path, config)
                results.append(result)
            except Exception as e:
                results.append(CloneResult(
                    success=False,
                    output_path=output_path,
                    error=str(e),
                    config=config or self.config
                ))

        return results


class VoiceSynthesizer:
    """Simple voice synthesis from parameters."""

    @staticmethod
    def generate_tone(frequency: float, duration: float,
                      sample_rate: int = 16000,
                      amplitude: float = 0.5) -> AudioSample:
        """Generate a simple sine wave tone."""
        num_samples = int(duration * sample_rate)
        samples = [amplitude * math.sin(2 * math.pi * frequency * i / sample_rate)
                   for i in range(num_samples)]

        return AudioSample(
            samples=samples,
            sample_rate=sample_rate,
            channels=1,
            bits_per_sample=16,
            duration=duration,
            format=AudioFormat.WAV_PCM_16
        )

    @staticmethod
    def generate_voice_like_tone(fundamental: float, duration: float,
                                  harmonics: int = 5,
                                  sample_rate: int = 16000,
                                  amplitude: float = 0.3) -> AudioSample:
        """Generate a voice-like tone with harmonics."""
        num_samples = int(duration * sample_rate)
        samples = []

        for i in range(num_samples):
            t = i / sample_rate
            val = 0.0
            for h in range(1, harmonics + 1):
                # Harmonic amplitude decreases with harmonic number
                h_amp = amplitude / (h * 1.5)
                val += h_amp * math.sin(2 * math.pi * fundamental * h * t)

            # Add slight vibrato
            vibrato = 1.0 + 0.005 * math.sin(2 * math.pi * 5.0 * t)
            val *= vibrato

            # Add slight noise for naturalness
            import random
            val += 0.005 * (random.random() * 2 - 1)

            samples.append(val)

        return AudioSample(
            samples=samples,
            sample_rate=sample_rate,
            channels=1,
            bits_per_sample=16,
            duration=duration,
            format=AudioFormat.WAV_PCM_16
        )

    @staticmethod
    def apply_envelope(audio: AudioSample, attack: float = 0.05,
                       decay: float = 0.1, sustain: float = 0.7,
                       release: float = 0.1) -> AudioSample:
        """Apply ADSR envelope to audio."""
        samples = audio.samples[:]
        sr = audio.sample_rate

        attack_samples = int(attack * sr)
        decay_samples = int(decay * sr)
        release_samples = int(release * sr)
        total = len(samples)

        for i in range(total):
            if i < attack_samples:
                # Attack phase
                factor = i / attack_samples if attack_samples > 0 else 1.0
            elif i < attack_samples + decay_samples:
                # Decay phase
                progress = (i - attack_samples) / decay_samples if decay_samples > 0 else 1.0
                factor = 1.0 - (1.0 - sustain) * progress
            elif i > total - release_samples:
                # Release phase
                progress = (total - i) / release_samples if release_samples > 0 else 1.0
                factor = sustain * progress
            else:
                # Sustain phase
                factor = sustain

            samples[i] *= factor

        return AudioSample(
            samples=samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=audio.duration,
            file_path=audio.file_path,
            format=audio.format
        )
