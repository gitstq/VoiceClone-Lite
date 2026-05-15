"""
Audio processing module - WAV file I/O, feature extraction, signal processing.
音频处理模块 - WAV文件读写、特征提取、信号处理
"""

import struct
import math
import json
import os
import hashlib
from typing import List, Tuple, Dict, Optional
from dataclasses import dataclass, field, asdict
from enum import Enum


class AudioFormat(Enum):
    """Supported audio formats."""
    WAV_PCM_16 = "wav_pcm_16"
    WAV_PCM_8 = "wav_pcm_8"
    WAV_FLOAT_32 = "wav_float_32"
    WAV_MULAW = "wav_mulaw"


@dataclass
class AudioSample:
    """Represents a loaded audio sample with metadata."""
    samples: List[float] = field(default_factory=list)
    sample_rate: int = 16000
    channels: int = 1
    bits_per_sample: int = 16
    duration: float = 0.0
    file_path: str = ""
    format: AudioFormat = AudioFormat.WAV_PCM_16

    @property
    def num_samples(self) -> int:
        return len(self.samples)

    def to_dict(self) -> dict:
        d = asdict(self)
        d['format'] = self.format.value
        return d


class WAVReader:
    """WAV file reader - supports PCM 8/16-bit, IEEE Float 32-bit, and μ-law."""

    @staticmethod
    def read(file_path: str) -> AudioSample:
        """Read a WAV file and return an AudioSample."""
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"Audio file not found: {file_path}")

        with open(file_path, 'rb') as f:
            data = f.read()

        if len(data) < 44:
            raise ValueError("Invalid WAV file: too small")

        # Parse RIFF header
        riff = data[0:4]
        if riff != b'RIFF':
            raise ValueError("Not a valid RIFF/WAV file")

        wave = data[8:12]
        if wave != b'WAVE':
            raise ValueError("Not a valid WAV file")

        # Parse format chunk
        fmt_offset = 12
        fmt_found = False
        audio_format = 0
        num_channels = 1
        sample_rate = 16000
        bits_per_sample = 16

        while fmt_offset < len(data) - 8:
            chunk_id = data[fmt_offset:fmt_offset + 4]
            chunk_size = struct.unpack('<I', data[fmt_offset + 4:fmt_offset + 8])[0]

            if chunk_id == b'fmt ':
                fmt_found = True
                audio_format = struct.unpack('<H', data[fmt_offset + 8:fmt_offset + 10])[0]
                num_channels = struct.unpack('<H', data[fmt_offset + 10:fmt_offset + 12])[0]
                sample_rate = struct.unpack('<I', data[fmt_offset + 12:fmt_offset + 16])[0]
                bits_per_sample = struct.unpack('<H', data[fmt_offset + 22:fmt_offset + 24])[0]
                break
            else:
                fmt_offset += 8 + chunk_size

        if not fmt_found:
            raise ValueError("No fmt chunk found in WAV file")

        # Find data chunk
        data_offset = 12
        data_size = 0
        while data_offset < len(data) - 8:
            chunk_id = data[data_offset:data_offset + 4]
            chunk_size = struct.unpack('<I', data[data_offset + 4:data_offset + 8])[0]
            if chunk_id == b'data':
                data_offset += 8
                data_size = chunk_size
                break
            data_offset += 8 + chunk_size

        if data_size == 0:
            raise ValueError("No data chunk found in WAV file")

        # Decode samples
        raw_data = data[data_offset:data_offset + data_size]
        samples = []

        if audio_format == 1:  # PCM
            if bits_per_sample == 16:
                num_values = len(raw_data) // 2
                for i in range(num_values):
                    val = struct.unpack('<h', raw_data[i * 2:i * 2 + 2])[0]
                    samples.append(val / 32768.0)
            elif bits_per_sample == 8:
                for b in raw_data:
                    samples.append((b - 128) / 128.0)
            else:
                raise ValueError(f"Unsupported PCM bit depth: {bits_per_sample}")
        elif audio_format == 3:  # IEEE Float
            if bits_per_sample == 32:
                num_values = len(raw_data) // 4
                for i in range(num_values):
                    val = struct.unpack('<f', raw_data[i * 4:i * 4 + 4])[0]
                    samples.append(val)
            else:
                raise ValueError(f"Unsupported float bit depth: {bits_per_sample}")
        elif audio_format == 7:  # μ-law
            for b in raw_data:
                samples.append(_mulaw_decode(b))
        else:
            raise ValueError(f"Unsupported audio format: {audio_format}")

        # Mix to mono if stereo
        if num_channels > 1:
            mono = []
            for i in range(0, len(samples) - num_channels + 1, num_channels):
                avg = sum(samples[i:i + num_channels]) / num_channels
                mono.append(avg)
            samples = mono

        duration = len(samples) / sample_rate if sample_rate > 0 else 0.0

        fmt_map = {1: AudioFormat.WAV_PCM_16, 3: AudioFormat.WAV_FLOAT_32, 7: AudioFormat.WAV_MULAW}
        if bits_per_sample == 8 and audio_format == 1:
            audio_fmt = AudioFormat.WAV_PCM_8
        else:
            audio_fmt = fmt_map.get(audio_format, AudioFormat.WAV_PCM_16)

        return AudioSample(
            samples=samples,
            sample_rate=sample_rate,
            channels=1,
            bits_per_sample=bits_per_sample,
            duration=duration,
            file_path=file_path,
            format=audio_fmt
        )


class WAVWriter:
    """WAV file writer - outputs 16-bit PCM."""

    @staticmethod
    def write(audio: AudioSample, output_path: str) -> str:
        """Write an AudioSample to a WAV file."""
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)

        # Clamp samples
        clamped = [max(-1.0, min(1.0, s)) for s in audio.samples]

        # Convert to 16-bit PCM
        pcm_data = bytearray()
        for s in clamped:
            val = int(s * 32767)
            val = max(-32768, min(32767, val))
            pcm_data.extend(struct.pack('<h', val))

        data_size = len(pcm_data)
        num_channels = audio.channels
        byte_rate = audio.sample_rate * num_channels * 2
        block_align = num_channels * 2

        with open(output_path, 'wb') as f:
            # RIFF header
            f.write(b'RIFF')
            f.write(struct.pack('<I', 36 + data_size))
            f.write(b'WAVE')

            # fmt chunk
            f.write(b'fmt ')
            f.write(struct.pack('<I', 16))
            f.write(struct.pack('<H', 1))  # PCM format
            f.write(struct.pack('<H', num_channels))
            f.write(struct.pack('<I', audio.sample_rate))
            f.write(struct.pack('<I', byte_rate))
            f.write(struct.pack('<H', block_align))
            f.write(struct.pack('<H', 16))

            # data chunk
            f.write(b'data')
            f.write(struct.pack('<I', data_size))
            f.write(pcm_data)

        return output_path


def _mulaw_decode(byte_val: int) -> float:
    """Decode μ-law compressed byte to float."""
    bias = 132
    mu = 255
    sign = 1 if byte_val < 128 else -1
    byte_val = byte_val & 0x7F
    if byte_val == 0:
        return 0.0
    magnitude = ((byte_val + bias) / mu) ** (1.0 / mu) * mu
    return sign * magnitude / 32768.0


class AudioProcessor:
    """Audio signal processing utilities."""

    @staticmethod
    def resample(audio: AudioSample, target_rate: int) -> AudioSample:
        """Resample audio to target sample rate using linear interpolation."""
        if audio.sample_rate == target_rate:
            return audio

        ratio = audio.sample_rate / target_rate
        new_length = int(len(audio.samples) / ratio)
        new_samples = []

        for i in range(new_length):
            src_pos = i * ratio
            idx = int(src_pos)
            frac = src_pos - idx

            if idx + 1 < len(audio.samples):
                val = audio.samples[idx] * (1 - frac) + audio.samples[idx + 1] * frac
            elif idx < len(audio.samples):
                val = audio.samples[idx]
            else:
                val = 0.0
            new_samples.append(val)

        duration = len(new_samples) / target_rate if target_rate > 0 else 0.0
        return AudioSample(
            samples=new_samples,
            sample_rate=target_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def normalize(audio: AudioSample, target_db: float = -3.0) -> AudioSample:
        """Normalize audio to target dB level."""
        if not audio.samples:
            return audio

        max_val = max(abs(s) for s in audio.samples)
        if max_val == 0:
            return audio

        target_amp = 10 ** (target_db / 20.0)
        scale = target_amp / max_val
        new_samples = [s * scale for s in audio.samples]

        return AudioSample(
            samples=new_samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=audio.duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def trim_silence(audio: AudioSample, threshold: float = 0.01, frame_size: int = 256) -> AudioSample:
        """Remove leading and trailing silence."""
        if not audio.samples:
            return audio

        # Find start
        start = 0
        for i in range(0, len(audio.samples), frame_size):
            frame = audio.samples[i:i + frame_size]
            rms = math.sqrt(sum(s * s for s in frame) / len(frame)) if frame else 0
            if rms > threshold:
                start = i
                break

        # Find end
        end = len(audio.samples)
        for i in range(len(audio.samples) - frame_size, -1, -frame_size):
            frame = audio.samples[i:i + frame_size]
            rms = math.sqrt(sum(s * s for s in frame) / len(frame)) if frame else 0
            if rms > threshold:
                end = min(i + frame_size, len(audio.samples))
                break

        trimmed = audio.samples[start:end]
        duration = len(trimmed) / audio.sample_rate if audio.sample_rate > 0 else 0.0

        return AudioSample(
            samples=trimmed,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def adjust_speed(audio: AudioSample, factor: float) -> AudioSample:
        """Adjust playback speed. factor > 1 = faster, factor < 1 = slower."""
        if factor <= 0:
            raise ValueError("Speed factor must be positive")

        new_length = int(len(audio.samples) / factor)
        new_samples = []

        for i in range(new_length):
            src_pos = i * factor
            idx = int(src_pos)
            frac = src_pos - idx

            if idx + 1 < len(audio.samples):
                val = audio.samples[idx] * (1 - frac) + audio.samples[idx + 1] * frac
            elif idx < len(audio.samples):
                val = audio.samples[idx]
            else:
                val = 0.0
            new_samples.append(val)

        duration = len(new_samples) / audio.sample_rate if audio.sample_rate > 0 else 0.0

        return AudioSample(
            samples=new_samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def adjust_pitch(audio: AudioSample, semitones: float) -> AudioSample:
        """Adjust pitch by semitones using resampling."""
        factor = 2 ** (semitones / 12.0)
        new_rate = int(audio.sample_rate / factor)
        new_rate = max(8000, min(48000, new_rate))
        resampled = AudioProcessor.resample(audio, new_rate)

        return AudioSample(
            samples=resampled.samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=len(resampled.samples) / audio.sample_rate if audio.sample_rate > 0 else 0.0,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def adjust_volume(audio: AudioSample, db_change: float) -> AudioSample:
        """Adjust volume by dB change."""
        scale = 10 ** (db_change / 20.0)
        new_samples = [s * scale for s in audio.samples]

        return AudioSample(
            samples=new_samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=audio.duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def fade_in(audio: AudioSample, duration_ms: float = 50.0) -> AudioSample:
        """Apply fade-in effect."""
        fade_samples = int(duration_ms / 1000.0 * audio.sample_rate)
        fade_samples = min(fade_samples, len(audio.samples))
        new_samples = audio.samples[:]

        for i in range(fade_samples):
            factor = i / fade_samples
            new_samples[i] *= factor

        return AudioSample(
            samples=new_samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=audio.duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def fade_out(audio: AudioSample, duration_ms: float = 50.0) -> AudioSample:
        """Apply fade-out effect."""
        fade_samples = int(duration_ms / 1000.0 * audio.sample_rate)
        fade_samples = min(fade_samples, len(audio.samples))
        new_samples = audio.samples[:]

        for i in range(fade_samples):
            factor = 1.0 - (i / fade_samples)
            idx = len(new_samples) - fade_samples + i
            if 0 <= idx < len(new_samples):
                new_samples[idx] *= factor

        return AudioSample(
            samples=new_samples,
            sample_rate=audio.sample_rate,
            channels=audio.channels,
            bits_per_sample=audio.bits_per_sample,
            duration=audio.duration,
            file_path=audio.file_path,
            format=audio.format
        )

    @staticmethod
    def concatenate(audio_list: List[AudioSample]) -> AudioSample:
        """Concatenate multiple audio samples."""
        if not audio_list:
            return AudioSample()

        all_samples = []
        sample_rate = audio_list[0].sample_rate

        for audio in audio_list:
            if audio.sample_rate != sample_rate:
                audio = AudioProcessor.resample(audio, sample_rate)
            all_samples.extend(audio.samples)

        duration = len(all_samples) / sample_rate if sample_rate > 0 else 0.0

        return AudioSample(
            samples=all_samples,
            sample_rate=sample_rate,
            channels=1,
            bits_per_sample=16,
            duration=duration,
            format=AudioFormat.WAV_PCM_16
        )

    @staticmethod
    def compute_rms(audio: AudioSample) -> float:
        """Compute RMS energy of audio."""
        if not audio.samples:
            return 0.0
        return math.sqrt(sum(s * s for s in audio.samples) / len(audio.samples))

    @staticmethod
    def compute_zero_crossing_rate(audio: AudioSample, frame_size: int = 256) -> float:
        """Compute average zero-crossing rate."""
        if len(audio.samples) < 2:
            return 0.0

        crossings = 0
        total = 0
        for i in range(0, len(audio.samples) - 1, frame_size):
            frame = audio.samples[i:i + frame_size]
            for j in range(len(frame) - 1):
                if (frame[j] >= 0 and frame[j + 1] < 0) or (frame[j] < 0 and frame[j + 1] >= 0):
                    crossings += 1
            total += len(frame) - 1

        return crossings / total if total > 0 else 0.0
