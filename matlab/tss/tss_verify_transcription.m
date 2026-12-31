function out = tss_verify_transcription(out_file)
%   Layer:        L2
%   WP:           WP8
%   Claims:       C1
%   Status:       implemented
%   Requirements: INS-10
%
%   Evaluate the MATLAB transcription of the link budget over the shared input cases and write the result for the Python
%   comparison (verification level V2, docs/matlab-python-bridge.md).
%
%   Inputs
%     out_file   optional output path.  Default: <repo>/data/bridge/matlab/transcription_matlab.json
%
%   Outputs
%     out        the struct that was written
%
%   READS   tests/fixtures/bridge/transcription_cases.json   (written by scripts/make_transcription_fixtures.py)
%   WRITES  data/bridge/matlab/transcription_matlab.json
%
%   What is evaluated: tss_sky_temperature over the models and frequencies of the cases, tss_collision_frequency over the grid of
%   density and temperature, and tss_link_budget (with the reflection height and the absorption it calls) for every case and
%   frequency.  Every case carries the whole configuration, so the MATLAB defaults of tss_config are never used.  NaN is written as null.
%
%   This file compares nothing.  The comparison is Python's: tss.studies.transcription.compare, run by `tss study transcription` and
%   by `tss verify --level V2`.  The Python link budget is the reference (docs/adr/0002).
%
%   Usage (from the repository root):
%     matlab -batch "addpath('matlab'); startup_tss; tss_verify_transcription"

root = tss_repo_root();
if nargin < 1 || isempty(out_file)
    out_file = fullfile(root, 'data', 'bridge', 'matlab', 'transcription_matlab.json');
end
cases_file = fullfile(root, 'tests', 'fixtures', 'bridge', 'transcription_cases.json');
if ~isfile(cases_file)
    error('tss_verify_transcription:cases', 'no cases at %s; run python scripts/make_transcription_fixtures.py', cases_file);
end
cases = jsondecode(fileread(cases_file));

out = struct('version', cases.version, 'matlab', version, 'sky', struct(), 'collision', [], 'link', struct());

% --- sky temperature -----------------------------------------------------------------------------
f_mhz = cases.sky.f_mhz(:)';
models = cases.sky.models;
if ischar(models), models = {models}; end
for k = 1:numel(models)
    m = models{k};
    out.sky.(m) = tss_sky_temperature(f_mhz, m);
end

% --- collision frequency -------------------------------------------------------------------------
ne = cases.collision.ne(:);
te = cases.collision.te(:);
nu = zeros(numel(ne), numel(te));
for i = 1:numel(ne)
    for j = 1:numel(te)
        nu(i, j) = tss_collision_frequency(ne(i), te(j));
    end
end
out.collision = nu;

% --- link budget ---------------------------------------------------------------------------------
fields = {'f_mhz', 'tx_power_dbw', 'tx_gain_dbi', 'eirp_dbw', 'path_loss_db', 'absorption_db', 'pol_loss_db', ...
          'extra_loss_db', 'rx_gain_dbi', 'rx_power_dbw', 'sky_temp_k', 'ant_temp_k', 'sys_temp_k', 'noise_bw_hz', ...
          'noise_dbw', 'snr_single_db', 'integration_db', 'snr_db', 'h_refl_km', 'rx_efficiency_db'};
link = cases.link;
for k = 1:numel(link)
    name = link(k).name;
    cfg = link(k).cfg;
    cfg.absorption_legacy = logical(cfg.absorption_legacy);
    f = link(k).f_hz(:)';
    block = struct();
    for q = 1:numel(fields), block.(fields{q}) = nan(1, numel(f)); end
    block.status = cell(1, numel(f));
    for j = 1:numel(f)
        r = tss_link_budget(f(j), cfg);
        for q = 1:numel(fields)
            v = r.(fields{q});
            if isempty(v), v = NaN; end
            block.(fields{q})(j) = v;
        end
        block.status{j} = r.status;
    end
    out.link.(name) = block;
end

out_dir = fileparts(out_file);
if ~isfolder(out_dir), mkdir(out_dir); end
fid = fopen(out_file, 'w');
if fid < 0, error('tss_verify_transcription:write', 'could not open %s', out_file); end
fprintf(fid, '%s\n', jsonencode(out));
fclose(fid);
fprintf('tss_verify_transcription: %d link cases, wrote %s\n', numel(link), out_file);
end
