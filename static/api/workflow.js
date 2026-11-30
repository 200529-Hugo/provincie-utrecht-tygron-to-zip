import {jsonRequest} from './client.js';

/**
 * @param {import('./models/requests.js').InspectRequest} payload
 * @returns {Promise<import('./models/responses.js').InspectResponse>}
 */
export function inspectScenario(payload, options = {}) {
    return jsonRequest('/api/inspect', payload, options);
}

/**
 * @param {import('./models/requests.js').ExportRequest} payload
 * @returns {Promise<import('./models/responses.js').ExportResponse>}
 */
export function exportDossier(payload, options = {}) {
    return jsonRequest('/api/export', payload, options);
}

/**
 * @param {string} jobId
 * @returns {Promise<import('./models/responses.js').ExportProgressResponse>}
 */
export function exportProgress(jobId) {
    return jsonRequest(`/api/export/progress?job_id=${encodeURIComponent(jobId)}`, undefined, {redirectOnUnauthorized: false});
}
