"""
Tests for VoiceClone-Lite - Core module tests.
"""

import sys
import os
import math
import json
import tempfile
import struct

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from voiceclone_lite.audio import (
    AudioSample, AudioProcessor, WAVReader, WAVWriter, AudioFormat
)
from voiceclone_lite.features import (
    VoiceFingerprint, VoiceFeatureExtractor, VoiceComparator, FeatureConfig,
    MFCCExtractor, SpectralAnalyzer, PitchDetector
)
from voiceclone_lite.database import VoiceDatabase
from voiceclone_lite.cloner import (
    VoiceCloner, CloneConfig, CloneMethod, VoiceSynthesizer
)


def create_test_wav(filepath: str, frequency: float = 440.0,
                    duration: float = 0.5, sample_rate: int = 16000,
                    amplitude: float = 0.5):
    """Create a test WAV file with a sine wave."""
    num_samples = int(duration * sample_rate)
    pcm_data = bytearray()

    for i in range(num_samples):
        val = amplitude * math.sin(2 * math.pi * frequency * i / sample_rate)
        sample = int(val * 32767)
        sample = max(-32768, min(32767, sample))
        pcm_data.extend(struct.pack('<h', sample))

    data_size = len(pcm_data)
    byte_rate = sample_rate * 2
    block_align = 2

    with open(filepath, 'wb') as f:
        f.write(b'RIFF')
        f.write(struct.pack('<I', 36 + data_size))
        f.write(b'WAVE')
        f.write(b'fmt ')
        f.write(struct.pack('<I', 16))
        f.write(struct.pack('<H', 1))
        f.write(struct.pack('<H', 1))
        f.write(struct.pack('<I', sample_rate))
        f.write(struct.pack('<I', byte_rate))
        f.write(struct.pack('<H', block_align))
        f.write(struct.pack('<H', 16))
        f.write(b'data')
        f.write(struct.pack('<I', data_size))
        f.write(pcm_data)


class TestAudioIO:
    """Test WAV reading and writing."""

    def test_write_and_read(self):
        """Test WAV write then read round-trip."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "test.wav")
            samples = [0.5 * math.sin(2 * math.pi * 440 * i / 16000) for i in range(8000)]
            audio = AudioSample(samples=samples, sample_rate=16000, channels=1, bits_per_sample=16, duration=0.5)
            WAVWriter.write(audio, path)

            assert os.path.exists(path), "WAV file should be created"

            loaded = WAVReader.read(path)
            assert len(loaded.samples) == 8000, "Sample count should match"
            assert loaded.sample_rate == 16000, "Sample rate should match"
            assert abs(loaded.duration - 0.5) < 0.01, "Duration should match"

    def test_read_invalid_file(self):
        """Test reading non-existent file."""
        try:
            WAVReader.read("/nonexistent/file.wav")
            assert False, "Should raise FileNotFoundError"
        except FileNotFoundError:
            pass

    def test_read_invalid_format(self):
        """Test reading invalid WAV file."""
        with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as f:
            f.write(b'NOT_A_WAV_FILE')
            path = f.name
        try:
            WAVReader.read(path)
            assert False, "Should raise ValueError"
        except ValueError:
            pass
        finally:
            os.unlink(path)


class TestAudioProcessor:
    """Test audio processing functions."""

    def test_normalize(self):
        """Test audio normalization."""
        samples = [0.1, -0.05, 0.2, -0.15]
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.00025)
        normalized = AudioProcessor.normalize(audio, -3.0)
        assert len(normalized.samples) == 4, "Length should not change"

    def test_trim_silence(self):
        """Test silence trimming."""
        samples = [0.0] * 1000 + [0.5] * 1000 + [0.0] * 1000
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.1875)
        trimmed = AudioProcessor.trim_silence(audio, threshold=0.01)
        assert len(trimmed.samples) < len(audio.samples), "Should be shorter after trim"

    def test_adjust_speed(self):
        """Test speed adjustment."""
        samples = [float(i) for i in range(1000)]
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.0625)
        faster = AudioProcessor.adjust_speed(audio, 2.0)
        assert len(faster.samples) < len(audio.samples), "Faster should be shorter"

    def test_adjust_volume(self):
        """Test volume adjustment."""
        samples = [0.5, -0.3, 0.1]
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.0001875)
        louder = AudioProcessor.adjust_volume(audio, 6.0)
        assert abs(louder.samples[0]) > abs(audio.samples[0]), "Should be louder"

    def test_concatenate(self):
        """Test audio concatenation."""
        a1 = AudioSample(samples=[0.1, 0.2], sample_rate=16000, duration=0.000125)
        a2 = AudioSample(samples=[0.3, 0.4], sample_rate=16000, duration=0.000125)
        result = AudioProcessor.concatenate([a1, a2])
        assert len(result.samples) == 4, "Should have combined samples"

    def test_compute_rms(self):
        """Test RMS computation."""
        samples = [0.5, -0.5, 0.5, -0.5]
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.00025)
        rms = AudioProcessor.compute_rms(audio)
        assert abs(rms - 0.5) < 0.01, f"RMS should be ~0.5, got {rms}"

    def test_fade_in_out(self):
        """Test fade effects."""
        samples = [1.0] * 1000
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.0625)
        faded = AudioProcessor.fade_in(audio, 10.0)
        assert faded.samples[0] < 1.0, "Start should be quieter after fade-in"


class TestFeatureExtraction:
    """Test voice feature extraction."""

    def test_extract_fingerprint(self):
        """Test fingerprint extraction from audio."""
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "test.wav")
            create_test_wav(path, frequency=220, duration=1.0)

            audio = WAVReader.read(path)
            extractor = VoiceFeatureExtractor()
            fp = extractor.extract_fingerprint(audio, name="test_voice")

            assert fp.name == "test_voice", "Name should match"
            assert len(fp.mfcc_mean) == 13, "Should have 13 MFCC coefficients"
            assert fp.duration > 0, "Duration should be positive"
            assert fp.sample_rate == 16000, "Should be resampled to 16kHz"
            assert len(fp.id) > 0, "Should have an ID"

    def test_voice_comparison(self):
        """Test voice comparison scoring."""
        fp1 = VoiceFingerprint(
            id="1", name="voice1",
            mfcc_mean=[1.0, 2.0, 3.0, 0.5, -1.0, 0.3, -0.2, 0.8, -0.5, 0.1, -0.3, 0.7, -0.1],
            mfcc_std=[0.1, 0.2, 0.3, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1],
            pitch_mean=150.0, spectral_centroid_mean=2000.0,
            zero_crossing_rate=0.05, rms_energy=0.1
        )
        fp2 = VoiceFingerprint(
            id="2", name="voice2",
            mfcc_mean=[1.1, 2.1, 3.1, 0.6, -0.9, 0.4, -0.1, 0.9, -0.4, 0.2, -0.2, 0.8, 0.0],
            mfcc_std=[0.1, 0.2, 0.3, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1, 0.1],
            pitch_mean=155.0, spectral_centroid_mean=2100.0,
            zero_crossing_rate=0.055, rms_energy=0.11
        )

        result = VoiceComparator.compare(fp1, fp2)
        assert 'overall_score' in result, "Should have overall score"
        assert 0 <= result['overall_score'] <= 1, "Score should be 0-1"
        assert 'is_same_speaker' in result, "Should have speaker decision"

    def test_cosine_similarity(self):
        """Test cosine similarity."""
        a = [1.0, 0.0, 0.0]
        b = [1.0, 0.0, 0.0]
        sim = VoiceComparator.cosine_similarity(a, b)
        assert abs(sim - 1.0) < 0.001, "Identical vectors should have similarity 1"

    def test_short_audio_error(self):
        """Test that very short audio raises error."""
        samples = [0.1] * 100  # Very short
        audio = AudioSample(samples=samples, sample_rate=16000, duration=0.00625)
        extractor = VoiceFeatureExtractor()
        try:
            extractor.extract_fingerprint(audio)
            assert False, "Should raise ValueError for short audio"
        except ValueError:
            pass


class TestDatabase:
    """Test voice database operations."""

    def test_register_and_retrieve(self):
        """Test register and retrieve operations."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            db = VoiceDatabase(db_path)

            fp = VoiceFingerprint(
                id="test_001", name="Test Voice",
                mfcc_mean=[1.0] * 13, mfcc_std=[0.1] * 13,
                pitch_mean=150.0, duration=1.0, sample_rate=16000,
                created_at="2025-01-01T00:00:00"
            )

            db.register(fp)
            retrieved = db.get("test_001")
            assert retrieved is not None, "Should retrieve registered voice"
            assert retrieved.name == "Test Voice", "Name should match"

    def test_delete(self):
        """Test delete operation."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            db = VoiceDatabase(db_path)

            fp = VoiceFingerprint(
                id="del_001", name="Delete Me",
                mfcc_mean=[1.0] * 13, mfcc_std=[0.1] * 13,
                pitch_mean=150.0, duration=1.0, sample_rate=16000
            )
            db.register(fp)
            assert db.count() == 1, "Should have 1 voice"

            db.delete("del_001")
            assert db.count() == 0, "Should have 0 voices after delete"

    def test_search_by_name(self):
        """Test name search."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            db = VoiceDatabase(db_path)

            for i in range(3):
                fp = VoiceFingerprint(
                    id=f"search_{i}", name=f"Voice Sample {i}",
                    mfcc_mean=[float(i)] * 13, mfcc_std=[0.1] * 13,
                    pitch_mean=150.0, duration=1.0, sample_rate=16000
                )
                db.register(fp)

            results = db.search_by_name("Sample 1")
            assert len(results) == 1, "Should find exactly 1 match"

    def test_export_import(self):
        """Test export and import."""
        with tempfile.TemporaryDirectory() as tmpdir:
            db_path = os.path.join(tmpdir, "test.db")
            export_path = os.path.join(tmpdir, "export.json")
            import_path = os.path.join(tmpdir, "import.db")

            db = VoiceDatabase(db_path)
            fp = VoiceFingerprint(
                id="exp_001", name="Export Test",
                mfcc_mean=[1.0] * 13, mfcc_std=[0.1] * 13,
                pitch_mean=150.0, duration=1.0, sample_rate=16000
            )
            db.register(fp)

            db.export(export_path)
            assert os.path.exists(export_path), "Export file should exist"

            db2 = VoiceDatabase(import_path)
            count = db2.import_from(export_path)
            assert count == 1, "Should import 1 voice"
            assert db2.count() == 1, "Imported DB should have 1 voice"


class TestVoiceCloner:
    """Test voice cloning engine."""

    def test_clone_voice(self):
        """Test basic voice cloning."""
        with tempfile.TemporaryDirectory() as tmpdir:
            src_path = os.path.join(tmpdir, "source.wav")
            tgt_path = os.path.join(tmpdir, "target.wav")
            out_path = os.path.join(tmpdir, "output.wav")

            create_test_wav(src_path, frequency=220, duration=1.0)
            create_test_wav(tgt_path, frequency=330, duration=1.0)

            source = WAVReader.read(src_path)
            target = WAVReader.read(tgt_path)

            extractor = VoiceFeatureExtractor()
            target_fp = extractor.extract_fingerprint(target, name="target")

            config = CloneConfig(method=CloneMethod.PITCH_SHIFT)
            cloner = VoiceCloner(config)
            result = cloner.clone_voice(source, target_fp, out_path, config)

            assert result.success, f"Clone should succeed, got error: {result.error}"
            assert os.path.exists(out_path), "Output file should exist"

            # Verify output is valid WAV
            output = WAVReader.read(out_path)
            assert len(output.samples) > 0, "Output should have samples"

    def test_generate_tone(self):
        """Test tone generation."""
        tone = VoiceSynthesizer.generate_tone(440, 1.0)
        assert len(tone.samples) == 16000, "Should have correct number of samples"
        assert abs(tone.duration - 1.0) < 0.01, "Duration should be ~1s"

    def test_generate_voice_like(self):
        """Test voice-like tone generation."""
        tone = VoiceSynthesizer.generate_voice_like_tone(150, 1.0)
        assert len(tone.samples) == 16000, "Should have correct number of samples"

    def test_adsr_envelope(self):
        """Test ADSR envelope."""
        tone = VoiceSynthesizer.generate_tone(440, 1.0, amplitude=1.0)
        enveloped = VoiceSynthesizer.apply_envelope(tone)
        assert len(enveloped.samples) == len(tone.samples), "Length should not change"
        # Start should be at attack phase (near zero)
        assert abs(enveloped.samples[0]) < 0.01, "Attack should start near zero"
        # Peak should be during sustain
        mid = len(enveloped.samples) // 2
        assert abs(enveloped.samples[mid]) > 0, "Sustain should have signal"


def run_tests():
    """Run all tests."""
    print("=" * 60)
    print("VoiceClone-Lite Test Suite")
    print("=" * 60)

    tests = [
        ("Audio I/O", [
            TestAudioIO().test_write_and_read,
            TestAudioIO().test_read_invalid_file,
            TestAudioIO().test_read_invalid_format,
        ]),
        ("Audio Processor", [
            TestAudioProcessor().test_normalize,
            TestAudioProcessor().test_trim_silence,
            TestAudioProcessor().test_adjust_speed,
            TestAudioProcessor().test_adjust_volume,
            TestAudioProcessor().test_concatenate,
            TestAudioProcessor().test_compute_rms,
            TestAudioProcessor().test_fade_in_out,
        ]),
        ("Feature Extraction", [
            TestFeatureExtraction().test_extract_fingerprint,
            TestFeatureExtraction().test_voice_comparison,
            TestFeatureExtraction().test_cosine_similarity,
            TestFeatureExtraction().test_short_audio_error,
        ]),
        ("Database", [
            TestDatabase().test_register_and_retrieve,
            TestDatabase().test_delete,
            TestDatabase().test_search_by_name,
            TestDatabase().test_export_import,
        ]),
        ("Voice Cloner", [
            TestVoiceCloner().test_clone_voice,
            TestVoiceCloner().test_generate_tone,
            TestVoiceCloner().test_generate_voice_like,
            TestVoiceCloner().test_adsr_envelope,
        ]),
    ]

    total = 0
    passed = 0
    failed = 0
    errors = []

    for suite_name, suite_tests in tests:
        print(f"\n📋 {suite_name}")
        for test in suite_tests:
            total += 1
            try:
                test()
                passed += 1
                print(f"  ✅ {test.__name__}")
            except Exception as e:
                failed += 1
                errors.append((test.__name__, str(e)))
                print(f"  ❌ {test.__name__}: {e}")

    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{total} passed, {failed} failed")
    print(f"{'=' * 60}")

    if errors:
        print("\nFailed tests:")
        for name, err in errors:
            print(f"  ❌ {name}: {err}")

    return 0 if failed == 0 else 1


if __name__ == '__main__':
    sys.exit(run_tests())
