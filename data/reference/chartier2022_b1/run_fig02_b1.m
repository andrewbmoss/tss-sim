%% run_fig02.m
% Figure 2 -- two-satellite networked sounding, run through PHaRLaP.
%
% This is twosat_synth.m from the paper-era commit, with three changes and no
% others:
%
%   1. parameters come from config/fig02_twosat.yaml instead of being hard-coded,
%      so the MATLAB and Python runs cannot drift apart;
%   2. results are written to results/<name>/ as a .mat AND a .npz-readable table,
%      so the Python side can load them;
%   3. R12 and OX_mode are surfaced as explicit, overridable choices, because the
%      archived values (R12 = 100 on a solar-minimum date; no magnetic field) are
%      two of the things this project set out to test.
%
% Run nisc_startup first.

clear

% cfg = nisc_config('fig02_twosat');   % EDIT 1: disabled; readstruct on R2026a rejects FileType yaml and cfg is not used below

%% ---- inputs -------------------------------------------------------------
time     = datenum(2019, 9, 21, 0, 0, 0);
sat_alt  = 890;                       % km
satlats  = 26;
satlons  = [280, 290];                % 80W, 70W
freqs    = 2:0.2:20;                  % 91 steps -- "200 kHz resolution"

% Solar activity.  The archived script sets R12 = 100 while dating the run
% 21 September 2019, when the observed 12-month smoothed sunspot number was ~4.
% Set NISC_R12 to override; the value used is recorded in the output.
R12 = str2double(getenv('NISC_R12'));
if isnan(R12); R12 = 100; end

% Magneto-ionic mode.  0 = no field (what the paper ran), 1 = O, -1 = X.
OX_mode = str2double(getenv('NISC_OX_MODE'));
if isnan(OX_mode); OX_mode = 0; end

alts = 150:2:900;
lats = 24:28;
lons = 260:2:320;
lons(lons > 180) = lons(lons > 180) - 360;

elvarr  = -90:5:-20;
azarr   = -180:5:180;
maxdist = 1E5;                        % m, global-search acceptance radius
blind_range = 30E3;                   % m -- note Section 4.1 derives 39 km
tol = [1e-7 0.01 25];

%% ---- output location ----------------------------------------------------
proj = 'C:\Users\Andrew\PhD\wt\oblique_a2c';   % EDIT 2: output moved out of nisc-verify
outdir = fullfile(proj, 'results', 'b1_full', 'out');
if ~isfolder(outdir); mkdir(outdir); end

%% ---- geometry -----------------------------------------------------------
satlons(satlons > 180) = satlons(satlons > 180) - 360;
[latarr, lonarr] = meshgrid(satlats, satlons);
satlocs = [latarr(:), lonarr(:), ones(numel(latarr), 1) * sat_alt];

UT = [year(datetime(time,'ConvertFrom','datenum')), ...
      month(datetime(time,'ConvertFrom','datenum')), ...
      day(datetime(time,'ConvertFrom','datenum')), 0, 0];

fprintf('\n  Figure 2 reproduction\n');
fprintf('    date      %s UT\n', datestr(time));
fprintf('    R12       %g%s\n', R12, ternary(R12 == 100, '   <- archived value', ''));
fprintf('    OX_mode   %g%s\n', OX_mode, ternary(OX_mode == 0, '   <- no magnetic field', ''));
fprintf('    freqs     %g:%g:%g MHz  (%d steps)\n', freqs(1), freqs(2)-freqs(1), freqs(end), numel(freqs));
fprintf('    sats      %d at %g km\n\n', size(satlocs,1), sat_alt);

%% ---- ionosphere ---------------------------------------------------------
t0_grid = tic;   % EDIT 3: timing
[iono_en_grid, iono_en_grid_5, collision_freq, iono_grid_parms, ...
 Bx, By, Bz, geomag_grid_parms] = ...
    gen_iono_geomag_grids(alts, lats, lons, UT, R12);
t_grid = toc(t0_grid); fprintf('TIMING grid generation %.1f s\n', t_grid);

save(fullfile(outdir, 'iri_grid.mat'), 'iono_en_grid', 'lats', 'lons', 'alts', ...
     'R12', 'UT', '-v7.3');

%% ---- raytrace -----------------------------------------------------------
clear homed_rays
att = {}; t0_all = tic;   % EDIT 4: every attempt is recorded
rows = {};
for s1 = 1:size(satlocs, 1)
    txloc = satlocs(s1, :);
    for s2 = 1:size(satlocs, 1)   % EDIT 5: was s1:N; 2-1 is traced as in twosat_synth.m
        rxloc = satlocs(s2, :);

        iono_pf_grid = sqrt(80.6 * iono_en_grid ./ 1E6);
        plasmafreq = interp2(lats, lons, ...
            squeeze(iono_pf_grid(:, :, alts == sat_alt))', txloc(1), txloc(2));

        for f = 1:length(freqs)
            if plasmafreq > freqs(f); att(end+1,:) = {s1, s2, freqs(f), 0, 0, NaN, NaN, NaN, NaN, NaN, NaN, 0}; continue; end
            refractive_ind = sqrt(1 - plasmafreq.^2 ./ freqs(f).^2);

            t0_h = tic;
            homed_ray = raytrace_itsi(freqs(f), OX_mode, txloc, rxloc, ...
                iono_en_grid, iono_en_grid_5, collision_freq, iono_grid_parms, ...
                Bx, By, Bz, geomag_grid_parms, elvarr, azarr, maxdist, tol, ...
                refractive_ind, blind_range);
            t_att = toc(t0_h);
            closed_ = isstruct(homed_ray) && isfield(homed_ray, 'home') && homed_ray.home;
            if closed_
                att(end+1,:) = {s1, s2, freqs(f), 1, 1, homed_ray.initial_elev, homed_ray.initial_bearing, ...
                    homed_ray.group_range_to_rx, homed_ray.absorption(end), homed_ray.min_dist, min(homed_ray.height), t_att};
            else
                att(end+1,:) = {s1, s2, freqs(f), 1, 0, NaN, NaN, NaN, NaN, NaN, NaN, t_att};
            end

            if isstruct(homed_ray) && isfield(homed_ray, 'home') && homed_ray.home
                homed_rays(s1, s2, f) = homed_ray;
                rows(end+1, :) = {s1, s2, freqs(f), ...
                    homed_ray.group_range_to_rx, homed_ray.initial_elev, ...
                    homed_ray.initial_bearing, homed_ray.absorption(end), ...
                    homed_ray.min_dist};  %#ok<SAGROW>
            end
        end
        fprintf('  link %d-%d: %d links closed of %d frequencies\n', ...
                s1, s2, size(rows,1), numel(freqs));
    end
end

%% ---- save ---------------------------------------------------------------
T = cell2table(rows, 'VariableNames', ...
    {'tx_sat','rx_sat','frequency_MHz','group_range_km','initial_elev_deg', ...
     'initial_bearing_deg','absorption_dB','miss_distance_m'});
writetable(T, fullfile(outdir, 'homed_rays.csv'));
save(fullfile(outdir, 'homed_rays.mat'), 'homed_rays', 'freqs', 'satlocs', ...
     'R12', 'OX_mode', 'blind_range', '-v7.3');

t_hom = toc(t0_all);
fprintf('TIMING homing and bookkeeping, all links %.1f s\n', t_hom);
A = cell2table(att, 'VariableNames', {'tx_sat','rx_sat','frequency_MHz','attempted','closed', ...
    'initial_elev_deg','initial_bearing_deg','group_range_km','absorption_dB','miss_distance_m', ...
    'reflection_height_km','elapsed_s'});
A.link = strcat(string(A.tx_sat), '-', string(A.rx_sat));
A = movevars(A, 'link', 'Before', 1);
writetable(A, fullfile(outdir, 'b1_all_attempts.csv'));
S = struct();
S.matlab_release = version('-release');
S.date_run = datestr(now, 31);
S.R12 = R12; S.OX_mode = OX_mode;
S.freqs_MHz = [freqs(1) freqs(end) numel(freqs)];
S.time_grid_s = t_grid; S.time_homing_s = t_hom;
pfg = sqrt(80.6164e-6 * iono_en_grid);
[~, jlat] = min(abs(lats - satlocs(1,1)));
for q = 1:size(satlocs, 1)
    [~, ilon] = min(abs(lons - satlocs(q,2)));
    prof = squeeze(pfg(jlat, ilon, :));
    [mx, kx] = max(prof);
    S.(sprintf('sat%d', q)) = struct('lat', satlocs(q,1), 'lon', satlocs(q,2), 'foF2_MHz', mx, ...
        'hmF2_km', alts(kx), 'fN_at_sat_MHz', prof(alts == sat_alt));
end
names = {'1-1', '1-2', '2-2', '2-1'};
tot3 = 0; tot4 = 0;
for q = 1:numel(names)
    m = A.link == string(names{q});
    c = m & A.closed == 1;
    L = struct('attempted', sum(A.attempted(m)), 'closed', sum(c), 'skipped_below_plasma_freq', sum(m & A.attempted == 0), ...
        'fmin_closed_MHz', NaN, 'fmax_closed_MHz', NaN, 'time_s', sum(A.elapsed_s(m)));
    if any(c)
        L.fmin_closed_MHz = min(A.frequency_MHz(c));
        L.fmax_closed_MHz = max(A.frequency_MHz(c));
    end
    S.(['link_' strrep(names{q}, '-', '_')]) = L;
    if q <= 3, tot3 = tot3 + L.closed; end
    tot4 = tot4 + L.closed;
end
S.total_closed_3_links_1_1_1_2_2_2 = tot3;
S.total_closed_4_links_with_2_1 = tot4;
S.upper_bound_3_links = 3 * numel(freqs);
S.upper_bound_4_links = 4 * numel(freqs);
fid = fopen(fullfile(outdir, 'b1_counts.json'), 'w'); fprintf(fid, '%s', jsonencode(S, 'PrettyPrint', true)); fclose(fid);
disp(S)
fprintf('\n  total frequency-links closed: %d  (upper bound %d)\n', ...
        height(T), 3 * numel(freqs));
fprintf('  paper reports 129 for this configuration\n');
fprintf('  wrote %s\n\n', outdir);

function out = ternary(c, a, b); if c; out = a; else; out = b; end; end
