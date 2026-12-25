
import hashlib
from pathlib import Path


class ReferenceIntegrity:
    def __init__(self, workspace, reference_files):
        self.workspace = Path(workspace).resolve()

        self.reference_files = tuple(
            self._safe_path(path)
            for path in reference_files
        )

        if not self.reference_files:
            raise ValueError("Reference files are required")

        self._baseline = {
            path: self._hash_file(path)
            for path in self.reference_files
        }

    def _safe_path(self, path):
        target = (self.workspace / path).resolve()

        if not target.is_relative_to(self.workspace):
            raise ValueError("Path outside workspace")

        return target

    @staticmethod
    def _hash_file(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def verify(self):
        changed = []
        missing = []

        for path, original_hash in self._baseline.items():
            relative = path.relative_to(
                self.workspace
            ).as_posix()

            if not path.is_file():
                missing.append(relative)
                continue

            if self._hash_file(path) != original_hash:
                changed.append(relative)

        return {
            "valid": not changed and not missing,
            "changed": changed,
            "missing": missing,
        }
