"""
VoiceClone-Lite CLI - Command-line interface for voice cloning engine.
语音克隆引擎CLI命令行入口
"""

import sys
import os
import argparse
import json
import time
from typing import List, Optional

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from voiceclone_lite import __version__
from voiceclone_lite.audio import (
    AudioSample, AudioProcessor, WAVReader, WAVWriter, AudioFormat
)
from voiceclone_lite.features import (
    VoiceFingerprint, VoiceFeatureExtractor, VoiceComparator, FeatureConfig
)
from voiceclone_lite.database import VoiceDatabase
from voiceclone_lite.cloner import (
    VoiceCloner, CloneConfig, CloneMethod, VoiceSynthesizer, CloneResult
)
from voiceclone_lite.tui import TUI, Colors


def cmd_register(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Register a voice from audio file."""
    tui.header("Voice Registration", "Extract and register a voice fingerprint")

    if not os.path.exists(args.file):
        tui.error(f"File not found: {args.file}")
        return 1

    try:
        audio = WAVReader.read(args.file)
        tui.info(f"Loaded: {args.file} ({audio.duration:.2f}s, {audio.sample_rate}Hz)")

        # Show waveform
        tui.audio_waveform(audio)

        fp = extractor.extract_fingerprint(audio, name=args.name, metadata={
            'source_file': args.file
        })

        tui.fingerprint_card(fp)

        voice_id = db.register(fp)
        tui.success(f"Voice registered successfully! ID: {voice_id}")

        return 0
    except Exception as e:
        tui.error(f"Registration failed: {e}")
        return 1


def cmd_compare(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Compare two audio files for voice similarity."""
    tui.header("Voice Comparison", "Compare two voices for similarity")

    if not os.path.exists(args.file1) or not os.path.exists(args.file2):
        tui.error("One or both files not found")
        return 1

    try:
        audio1 = WAVReader.read(args.file1)
        audio2 = WAVReader.read(args.file2)

        tui.info(f"File 1: {args.file1} ({audio1.duration:.2f}s)")
        tui.info(f"File 2: {args.file2} ({audio2.duration:.2f}s)")

        fp1 = extractor.extract_fingerprint(audio1, name="voice_1")
        fp2 = extractor.extract_fingerprint(audio2, name="voice_2")

        result = VoiceComparator.compare(fp1, fp2)
        tui.comparison_report(result)

        if args.json:
            print()
            print(json.dumps(result, indent=2))

        return 0
    except Exception as e:
        tui.error(f"Comparison failed: {e}")
        return 1


def cmd_clone(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Clone voice from source to match target."""
    tui.header("Voice Cloning", "Transform source voice to match target voice")

    if not os.path.exists(args.source):
        tui.error(f"Source file not found: {args.source}")
        return 1

    if not os.path.exists(args.target):
        tui.error(f"Target file not found: {args.target}")
        return 1

    try:
        # Load source audio
        source_audio = WAVReader.read(args.source)
        tui.info(f"Source: {args.source} ({source_audio.duration:.2f}s)")

        # Extract target fingerprint
        target_audio = WAVReader.read(args.target)
        target_fp = extractor.extract_fingerprint(target_audio, name="target_voice")

        tui.info(f"Target: {args.target} ({target_audio.duration:.2f}s)")
        tui.info(f"Target pitch: {target_fp.pitch_mean:.1f} Hz")

        # Configure clone
        config = CloneConfig(
            method=CloneMethod(args.method),
            pitch_adjustment=args.pitch,
            speed_adjustment=args.speed,
            volume_adjustment=args.volume,
            formant_shift=args.formant,
            blend_factor=args.blend,
            normalize=not args.no_normalize,
            trim_silence=not args.no_trim
        )

        # Clone
        output_path = args.output or f"cloned_{os.path.basename(args.source)}"
        cloner = VoiceCloner(config)
        tui.info("Cloning voice...")
        start_time = time.time()

        result = cloner.clone_voice(source_audio, target_fp, output_path, config)

        elapsed = time.time() - start_time
        tui.info(f"Completed in {elapsed:.2f}s")

        if result.success:
            tui.success(f"Voice cloned! Output: {result.output_path}")
            tui.info(f"Duration: {result.duration:.2f}s")
            tui.info(f"Similarity score: {result.similarity_score:.4f}")
            return 0
        else:
            tui.error(f"Clone failed: {result.error}")
            return 1

    except Exception as e:
        tui.error(f"Clone failed: {e}")
        return 1


def cmd_list(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """List all registered voices."""
    tui.header("Voice Database", f"{db.count()} registered voices")

    voices = db.list_all()
    if not voices:
        tui.info("No voices registered yet. Use 'register' command to add voices.")
        return 0

    if args.json:
        print(json.dumps([fp.to_dict() for fp in voices], indent=2, ensure_ascii=False))
        return 0

    for i, fp in enumerate(voices):
        tui.fingerprint_card(fp, i)

    return 0


def cmd_identify(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Identify a voice from audio file."""
    tui.header("Voice Identification", "Identify who is speaking")

    if not os.path.exists(args.file):
        tui.error(f"File not found: {args.file}")
        return 1

    if db.count() == 0:
        tui.error("No voices registered in database. Register voices first.")
        return 1

    try:
        audio = WAVReader.read(args.file)
        tui.info(f"Loaded: {args.file} ({audio.duration:.2f}s)")

        query_fp = extractor.extract_fingerprint(audio, name="query")
        tui.info(f"Query pitch: {query_fp.pitch_mean:.1f} Hz")

        threshold = args.threshold
        matches = db.identify(query_fp, threshold)

        if matches:
            tui.section(f"Matches (threshold: {threshold})")
            for match in matches:
                tui.similarity_meter(match['score'], f"{match['voice_name']} ({match['voice_id']})")
                if args.verbose:
                    tui.comparison_report(match['details'])
        else:
            tui.warning(f"No match found above threshold {threshold}")

        return 0
    except Exception as e:
        tui.error(f"Identification failed: {e}")
        return 1


def cmd_delete(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Delete a voice from database."""
    voice_id = args.voice_id
    fp = db.get(voice_id)

    if not fp:
        tui.error(f"Voice ID '{voice_id}' not found")
        return 1

    tui.info(f"Deleting voice: {fp.name} ({voice_id})")
    if db.delete(voice_id):
        tui.success("Voice deleted successfully")
        return 0
    else:
        tui.error("Delete failed")
        return 1


def cmd_analyze(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Analyze audio file features."""
    tui.header("Audio Analysis", "Extract and display voice features")

    if not os.path.exists(args.file):
        tui.error(f"File not found: {args.file}")
        return 1

    try:
        audio = WAVReader.read(args.file)
        tui.info(f"File: {args.file}")
        tui.info(f"Duration: {audio.duration:.2f}s")
        tui.info(f"Sample Rate: {audio.sample_rate} Hz")
        tui.info(f"Channels: {audio.channels}")
        tui.info(f"Bits: {audio.bits_per_sample}")

        tui.audio_waveform(audio)

        fp = extractor.extract_fingerprint(audio, name="analysis")
        tui.fingerprint_card(fp)

        if args.json:
            print()
            print(json.dumps(fp.to_dict(), indent=2, ensure_ascii=False))

        return 0
    except Exception as e:
        tui.error(f"Analysis failed: {e}")
        return 1


def cmd_export(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Export voice database."""
    tui.header("Export Database")

    output_path = args.output or "voiceclone_export.json"
    path = db.export(output_path)
    tui.success(f"Database exported to: {path}")
    tui.info(f"Total voices: {db.count()}")
    return 0


def cmd_import(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Import voice database."""
    tui.header("Import Database")

    if not os.path.exists(args.file):
        tui.error(f"File not found: {args.file}")
        return 1

    count = db.import_from(args.file, overwrite=args.overwrite)
    tui.success(f"Imported {count} voices from: {args.file}")
    return 0


def cmd_stats(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Show database statistics."""
    tui.header("Database Statistics")
    stats = db.stats()
    tui.stats_dashboard(stats)
    return 0


def cmd_batch(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Batch clone multiple files."""
    tui.header("Batch Voice Cloning")

    if not os.path.exists(args.target):
        tui.error(f"Target file not found: {args.target}")
        return 1

    if not os.path.isdir(args.source_dir):
        tui.error(f"Source directory not found: {args.source_dir}")
        return 1

    # Find WAV files
    wav_files = []
    for f in os.listdir(args.source_dir):
        if f.lower().endswith('.wav'):
            wav_files.append(os.path.join(args.source_dir, f))

    if not wav_files:
        tui.error("No WAV files found in source directory")
        return 1

    tui.info(f"Found {len(wav_files)} WAV files")

    # Extract target fingerprint
    target_audio = WAVReader.read(args.target)
    target_fp = extractor.extract_fingerprint(target_audio, name="batch_target")

    config = CloneConfig(
        method=CloneMethod(args.method),
        normalize=not args.no_normalize
    )

    cloner = VoiceCloner(config)
    results = cloner.batch_clone(wav_files, target_fp, args.output_dir, config)

    success = sum(1 for r in results if r.success)
    failed = len(results) - success

    tui.success(f"Batch clone complete: {success} succeeded, {failed} failed")
    tui.info(f"Output directory: {args.output_dir}")

    return 0


def cmd_generate(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Generate a test audio file."""
    tui.header("Generate Test Audio")

    freq = args.frequency
    duration = args.duration
    output = args.output or f"test_tone_{freq}hz.wav"

    if args.voice_like:
        audio = VoiceSynthesizer.generate_voice_like_tone(
            fundamental=freq, duration=duration,
            harmonics=args.harmonics,
            sample_rate=args.sample_rate
        )
        audio = VoiceSynthesizer.apply_envelope(audio)
    else:
        audio = VoiceSynthesizer.generate_tone(
            frequency=freq, duration=duration,
            sample_rate=args.sample_rate
        )

    WAVWriter.write(audio, output)
    tui.success(f"Generated: {output} ({duration}s, {freq}Hz)")
    return 0


def cmd_interactive(args, tui: TUI, db: VoiceDatabase, extractor: VoiceFeatureExtractor):
    """Interactive TUI mode."""
    tui.clear()
    tui.header("VoiceClone-Lite Interactive Mode", f"v{__version__}")

    while True:
        choice = tui.menu("Main Menu", [
            "🎤 Register a voice",
            "🔍 Analyze audio file",
            "⚖️ Compare two voices",
            "🎭 Clone voice",
            "🔎 Identify voice",
            "📋 List registered voices",
            "📊 Database statistics",
            "🔊 Generate test audio",
            "📤 Export database",
            "📥 Import database",
        ])

        if choice == -1:
            tui.info("Goodbye!")
            break
        elif choice == 0:
            path = input(tui.c("  ▸ Audio file path: ", Colors.CYAN)).strip()
            name = input(tui.c("  ▸ Voice name: ", Colors.CYAN)).strip()
            if path and name:
                args_obj = argparse.Namespace(file=path, name=name)
                cmd_register(args_obj, tui, db, extractor)
            else:
                tui.warning("File path and name required")
        elif choice == 1:
            path = input(tui.c("  ▸ Audio file path: ", Colors.CYAN)).strip()
            if path:
                args_obj = argparse.Namespace(file=path, json=False)
                cmd_analyze(args_obj, tui, db, extractor)
        elif choice == 2:
            f1 = input(tui.c("  ▸ File 1: ", Colors.CYAN)).strip()
            f2 = input(tui.c("  ▸ File 2: ", Colors.CYAN)).strip()
            if f1 and f2:
                args_obj = argparse.Namespace(file1=f1, file2=f2, json=False)
                cmd_compare(args_obj, tui, db, extractor)
        elif choice == 3:
            src = input(tui.c("  ▸ Source file: ", Colors.CYAN)).strip()
            tgt = input(tui.c("  ▸ Target file: ", Colors.CYAN)).strip()
            out = input(tui.c("  ▸ Output file (Enter for default): ", Colors.CYAN)).strip()
            if src and tgt:
                args_obj = argparse.Namespace(
                    source=src, target=tgt, output=out or None,
                    method='hybrid', pitch=0, speed=1.0, volume=0,
                    formant=0, blend=0.5, no_normalize=False, no_trim=False
                )
                cmd_clone(args_obj, tui, db, extractor)
        elif choice == 4:
            path = input(tui.c("  ▸ Audio file: ", Colors.CYAN)).strip()
            threshold = input(tui.c("  ▸ Threshold (default 0.65): ", Colors.CYAN)).strip()
            if path:
                args_obj = argparse.Namespace(
                    file=path,
                    threshold=float(threshold) if threshold else 0.65,
                    verbose=False
                )
                cmd_identify(args_obj, tui, db, extractor)
        elif choice == 5:
            cmd_list(argparse.Namespace(json=False), tui, db, extractor)
        elif choice == 6:
            cmd_stats(argparse.Namespace(), tui, db, extractor)
        elif choice == 7:
            freq = input(tui.c("  ▸ Frequency Hz (default 220): ", Colors.CYAN)).strip()
            dur = input(tui.c("  ▸ Duration seconds (default 2): ", Colors.CYAN)).strip()
            voice = input(tui.c("  ▸ Voice-like? (y/n, default y): ", Colors.CYAN)).strip().lower()
            args_obj = argparse.Namespace(
                frequency=int(freq) if freq else 220,
                duration=float(dur) if dur else 2.0,
                output=None,
                voice_like=voice != 'n',
                harmonics=5,
                sample_rate=16000
            )
            cmd_generate(args_obj, tui, db, extractor)
        elif choice == 8:
            out = input(tui.c("  ▸ Output path (default: voiceclone_export.json): ", Colors.CYAN)).strip()
            cmd_export(argparse.Namespace(output=out or None), tui, db, extractor)
        elif choice == 9:
            path = input(tui.c("  ▸ Import file path: ", Colors.CYAN)).strip()
            if path:
                ow = input(tui.c("  ▸ Overwrite existing? (y/n): ", Colors.CYAN)).strip().lower()
                cmd_import(argparse.Namespace(
                    file=path,
                    overwrite=ow == 'y'
                ), tui, db, extractor)

        input(tui.dim("\n  Press Enter to continue..."))

    return 0


def main():
    """Main CLI entry point."""
    parser = argparse.ArgumentParser(
        prog='voiceclone',
        description='🎙️ VoiceClone-Lite - Lightweight Local AI Voice Cloning Engine CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  voiceclone register audio.wav --name "Alice"
  voiceclone compare voice1.wav voice2.wav
  voiceclone clone source.wav target.wav -o output.wav
  voiceclone identify unknown.wav --threshold 0.65
  voiceclone analyze recording.wav
  voiceclone list
  voiceclone interactive
        """
    )

    parser.add_argument('-v', '--version', action='version', version=f'VoiceClone-Lite v{__version__}')
    parser.add_argument('--db', default='~/.voiceclone/voices.db', help='Database path')

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # register
    p_reg = subparsers.add_parser('register', help='Register a voice fingerprint')
    p_reg.add_argument('file', help='Audio file path (WAV)')
    p_reg.add_argument('--name', '-n', required=True, help='Voice name')

    # compare
    p_cmp = subparsers.add_parser('compare', help='Compare two voices')
    p_cmp.add_argument('file1', help='First audio file')
    p_cmp.add_argument('file2', help='Second audio file')
    p_cmp.add_argument('--json', '-j', action='store_true', help='Output as JSON')

    # clone
    p_clone = subparsers.add_parser('clone', help='Clone voice')
    p_clone.add_argument('source', help='Source audio file')
    p_clone.add_argument('target', help='Target voice reference file')
    p_clone.add_argument('-o', '--output', help='Output file path')
    p_clone.add_argument('--method', '-m', choices=['pitch_shift', 'formant_shift', 'spectral_morph', 'hybrid'],
                         default='hybrid', help='Cloning method')
    p_clone.add_argument('--pitch', '-p', type=float, default=0.0, help='Pitch adjustment (semitones)')
    p_clone.add_argument('--speed', '-s', type=float, default=1.0, help='Speed adjustment factor')
    p_clone.add_argument('--volume', type=float, default=0.0, help='Volume adjustment (dB)')
    p_clone.add_argument('--formant', '-f', type=float, default=0.0, help='Formant shift (semitones)')
    p_clone.add_argument('--blend', '-b', type=float, default=0.5, help='Blend factor (0-1)')
    p_clone.add_argument('--no-normalize', action='store_true', help='Skip normalization')
    p_clone.add_argument('--no-trim', action='store_true', help='Skip silence trimming')

    # list
    p_list = subparsers.add_parser('list', help='List registered voices')
    p_list.add_argument('--json', '-j', action='store_true', help='Output as JSON')

    # identify
    p_id = subparsers.add_parser('identify', help='Identify a voice')
    p_id.add_argument('file', help='Audio file to identify')
    p_id.add_argument('--threshold', '-t', type=float, default=0.65, help='Match threshold')
    p_id.add_argument('--verbose', '-v', action='store_true', help='Show detailed results')

    # delete
    p_del = subparsers.add_parser('delete', help='Delete a voice')
    p_del.add_argument('voice_id', help='Voice ID to delete')

    # analyze
    p_analyze = subparsers.add_parser('analyze', help='Analyze audio features')
    p_analyze.add_argument('file', help='Audio file path')
    p_analyze.add_argument('--json', '-j', action='store_true', help='Output as JSON')

    # export
    p_export = subparsers.add_parser('export', help='Export database')
    p_export.add_argument('-o', '--output', help='Output file path')

    # import
    p_import = subparsers.add_parser('import', help='Import database')
    p_import.add_argument('file', help='Import file path')
    p_import.add_argument('--overwrite', action='store_true', help='Overwrite existing')

    # stats
    subparsers.add_parser('stats', help='Show database statistics')

    # batch
    p_batch = subparsers.add_parser('batch', help='Batch clone voices')
    p_batch.add_argument('source_dir', help='Source directory with WAV files')
    p_batch.add_argument('target', help='Target voice reference file')
    p_batch.add_argument('-o', '--output-dir', default='./cloned_output', help='Output directory')
    p_batch.add_argument('--method', '-m', choices=['pitch_shift', 'formant_shift', 'spectral_morph', 'hybrid'],
                         default='hybrid', help='Cloning method')
    p_batch.add_argument('--no-normalize', action='store_true', help='Skip normalization')

    # generate
    p_gen = subparsers.add_parser('generate', help='Generate test audio')
    p_gen.add_argument('-f', '--frequency', type=int, default=220, help='Frequency (Hz)')
    p_gen.add_argument('-d', '--duration', type=float, default=2.0, help='Duration (seconds)')
    p_gen.add_argument('-o', '--output', help='Output file path')
    p_gen.add_argument('--voice-like', action='store_true', help='Generate voice-like tone')
    p_gen.add_argument('--harmonics', type=int, default=5, help='Number of harmonics')
    p_gen.add_argument('--sample-rate', type=int, default=16000, help='Sample rate')

    # interactive
    subparsers.add_parser('interactive', help='Interactive TUI mode')

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return 0

    # Initialize
    tui = TUI()
    db = VoiceDatabase(args.db)
    extractor = VoiceFeatureExtractor()

    # Route command
    cmd_map = {
        'register': cmd_register,
        'compare': cmd_compare,
        'clone': cmd_clone,
        'list': cmd_list,
        'identify': cmd_identify,
        'delete': cmd_delete,
        'analyze': cmd_analyze,
        'export': cmd_export,
        'import': cmd_import,
        'stats': cmd_stats,
        'batch': cmd_batch,
        'generate': cmd_generate,
        'interactive': cmd_interactive,
    }

    handler = cmd_map.get(args.command)
    if handler:
        return handler(args, tui, db, extractor)
    else:
        parser.print_help()
        return 1


if __name__ == '__main__':
    sys.exit(main())
