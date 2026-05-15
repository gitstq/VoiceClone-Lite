"""
Voice database management module - persistent storage for voice fingerprints.
声纹库管理模块 - 声纹特征的持久化存储
"""

import json
import os
import shutil
from typing import List, Optional, Dict
from datetime import datetime
from dataclasses import asdict

from .features import VoiceFingerprint, VoiceComparator


class VoiceDatabase:
    """Persistent voice fingerprint database using JSON storage."""

    def __init__(self, db_path: str = "~/.voiceclone/voices.db"):
        self.db_path = os.path.expanduser(db_path)
        self._fingerprints: Dict[str, VoiceFingerprint] = {}
        self._load()

    def _load(self):
        """Load database from disk."""
        if os.path.exists(self.db_path):
            try:
                with open(self.db_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                for fp_data in data.get('fingerprints', []):
                    fp = VoiceFingerprint.from_dict(fp_data)
                    self._fingerprints[fp.id] = fp
            except (json.JSONDecodeError, KeyError):
                self._fingerprints = {}

    def _save(self):
        """Save database to disk."""
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
        data = {
            'version': '1.0',
            'updated_at': datetime.now().isoformat(),
            'count': len(self._fingerprints),
            'fingerprints': [fp.to_dict() for fp in self._fingerprints.values()]
        }
        with open(self.db_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def register(self, fingerprint: VoiceFingerprint) -> str:
        """Register a new voice fingerprint."""
        if fingerprint.id in self._fingerprints:
            raise ValueError(f"Voice ID '{fingerprint.id}' already exists")
        self._fingerprints[fingerprint.id] = fingerprint
        self._save()
        return fingerprint.id

    def update(self, fingerprint: VoiceFingerprint) -> str:
        """Update an existing voice fingerprint."""
        if fingerprint.id not in self._fingerprints:
            raise ValueError(f"Voice ID '{fingerprint.id}' not found")
        self._fingerprints[fingerprint.id] = fingerprint
        self._save()
        return fingerprint.id

    def delete(self, voice_id: str) -> bool:
        """Delete a voice fingerprint by ID."""
        if voice_id in self._fingerprints:
            del self._fingerprints[voice_id]
            self._save()
            return True
        return False

    def get(self, voice_id: str) -> Optional[VoiceFingerprint]:
        """Get a voice fingerprint by ID."""
        return self._fingerprints.get(voice_id)

    def search_by_name(self, name: str) -> List[VoiceFingerprint]:
        """Search fingerprints by name (partial match)."""
        name_lower = name.lower()
        return [fp for fp in self._fingerprints.values()
                if name_lower in fp.name.lower()]

    def find_best_match(self, query_fp: VoiceFingerprint,
                        threshold: float = 0.5) -> Optional[Dict]:
        """Find the best matching voice in the database."""
        best_match = None
        best_score = 0.0

        for fp in self._fingerprints.values():
            if fp.id == query_fp.id:
                continue
            result = VoiceComparator.compare(query_fp, fp)
            if result['overall_score'] > best_score:
                best_score = result['overall_score']
                best_match = {
                    'voice': fp,
                    'score': result
                }

        if best_match and best_score >= threshold:
            return best_match
        return None

    def identify(self, query_fp: VoiceFingerprint,
                 threshold: float = 0.65) -> List[Dict]:
        """Identify a voice by comparing against all registered voices."""
        results = []
        for fp in self._fingerprints.values():
            if fp.id == query_fp.id:
                continue
            score = VoiceComparator.compare(query_fp, fp)
            if score['overall_score'] >= threshold:
                results.append({
                    'voice_id': fp.id,
                    'voice_name': fp.name,
                    'score': score['overall_score'],
                    'is_same_speaker': score['is_same_speaker'],
                    'details': score
                })

        results.sort(key=lambda x: x['score'], reverse=True)
        return results

    def list_all(self) -> List[VoiceFingerprint]:
        """List all registered voice fingerprints."""
        return list(self._fingerprints.values())

    def count(self) -> int:
        """Return the number of registered voices."""
        return len(self._fingerprints)

    def export(self, output_path: str) -> str:
        """Export database to a JSON file."""
        output_path = os.path.expanduser(output_path)
        os.makedirs(os.path.dirname(output_path) if os.path.dirname(output_path) else '.', exist_ok=True)
        data = {
            'exported_at': datetime.now().isoformat(),
            'count': len(self._fingerprints),
            'fingerprints': [fp.to_dict() for fp in self._fingerprints.values()]
        }
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return output_path

    def import_from(self, input_path: str, overwrite: bool = False) -> int:
        """Import fingerprints from a JSON file."""
        input_path = os.path.expanduser(input_path)
        with open(input_path, 'r', encoding='utf-8') as f:
            data = json.load(f)

        imported = 0
        for fp_data in data.get('fingerprints', []):
            fp = VoiceFingerprint.from_dict(fp_data)
            if fp.id in self._fingerprints and not overwrite:
                continue
            self._fingerprints[fp.id] = fp
            imported += 1

        self._save()
        return imported

    def clear(self):
        """Clear all fingerprints."""
        self._fingerprints = {}
        self._save()

    def stats(self) -> Dict:
        """Get database statistics."""
        fps = list(self._fingerprints.values())
        if not fps:
            return {
                'total_voices': 0,
                'avg_duration': 0.0,
                'pitch_range': (0, 0),
                'sample_rates': [],
                'oldest': None,
                'newest': None
            }

        durations = [fp.duration for fp in fps]
        pitches = [fp.pitch_mean for fp in fps if fp.pitch_mean > 0]
        rates = list(set(fp.sample_rate for fp in fps))
        dates = sorted([fp.created_at for fp in fps if fp.created_at])

        return {
            'total_voices': len(fps),
            'avg_duration': round(sum(durations) / len(durations), 2),
            'pitch_range': (round(min(pitches), 1), round(max(pitches), 1)) if pitches else (0, 0),
            'sample_rates': rates,
            'oldest': dates[0] if dates else None,
            'newest': dates[-1] if dates else None
        }
