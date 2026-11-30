import {t} from '../i18n.js';
import {exportProgress} from '../api/workflow.js';

const STEP_LABELS = {
    source: 'Brongegevens ophalen',
    prepare: 'Dossier voorbereiden',
    tables: 'Bronbestanden en tabellen schrijven',
    geopackage: 'GeoPackage maken',
    rasters: 'Rasters ophalen',
    report: 'Rapport schrijven',
    validation: 'Dossier controleren',
    package: 'Manifest en ZIP maken'
};
const SLOW_AFTER_SECONDS = 120;

export function createJobId() {
    const bytes = crypto.getRandomValues(new Uint8Array(16));
    return [...bytes].map(value => value.toString(16).padStart(2, '0')).join('');
}

export function progressText(progress, elapsed) {
    const seconds = Math.max(elapsed, progress?.elapsed || 0);
    if (!progress || progress.status === 'unknown' || !progress.step) {
        return t('Dossier wordt voorbereid… {seconds} s', {seconds});
    }
    const text = t('Stap {index} van {total}: {step} · {seconds} s', {
        index: progress.index, total: progress.total, step: t(STEP_LABELS[progress.step] || progress.step), seconds
    });
    return seconds >= SLOW_AFTER_SECONDS ? `${text}. ${t('Dit duurt langer dan normaal. De verwerking loopt nog.')}` : text;
}

/**
 * Vraag elke seconde de actieve exportstap op en toon die in het element.
 * De functie die terugkomt, stopt het opvragen.
 */
export function watchExportProgress(jobId, element) {
    const started = Date.now();
    let latest = null;
    let stopped = false;
    let timer;
    const render = () => {
        element.textContent = progressText(latest, Math.floor((Date.now() - started) / 1000));
    };
    const poll = async () => {
        if (stopped) return;
        latest = await exportProgress(jobId).catch(() => latest);
        if (stopped) return;
        render();
        timer = setTimeout(poll, 1000);
    };
    element.classList.add('busy');
    render();
    timer = setTimeout(poll, 400);
    return () => {
        stopped = true;
        clearTimeout(timer);
        element.classList.remove('busy');
    };
}
