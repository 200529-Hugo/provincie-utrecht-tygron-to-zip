import shutil
import time
from pathlib import Path

# Een export die nog bezig is, gebruikt een tijdelijke map. Die blijft minstens zo lang staan.
TEMP_PREFIX = '.scenario-dossier-'
TEMP_MIN_AGE = 60 * 60


class FileService:
    def __init__(self, export_dir: Path, docs_dir: Path):
        self.export_dir = export_dir
        self.docs_dir = docs_dir

    def archive(self, name: str) -> Path:
        path = self.export_dir / name
        if not path.is_file():
            raise FileNotFoundError(name)
        return path

    def cleanup(self, max_age: float, now: float | None = None) -> list[str]:
        """Verwijder dossiers en achtergebleven tijdelijke mappen die ouder zijn dan de bewaartermijn.

        Andere bestanden in de exportmap blijven staan. Geeft de verwijderde namen terug.
        """
        if not self.export_dir.is_dir():
            return []
        now = time.time() if now is None else now
        removed = []
        for path in self.export_dir.iterdir():
            try:
                age = now - path.stat().st_mtime
                if path.is_file() and path.suffix == '.zip' and age > max_age:
                    path.unlink()
                elif path.is_dir() and path.name.startswith(TEMP_PREFIX) and age > max(max_age, TEMP_MIN_AGE):
                    shutil.rmtree(path)
                else:
                    continue
            except OSError:
                continue
            removed.append(path.name)
        return removed

    def manual(self, language: str) -> str:
        name = 'WERKINSTRUCTIE.en.md' if language == 'en' else 'WERKINSTRUCTIE.md'
        return (self.docs_dir / name).read_text(encoding='utf-8')
