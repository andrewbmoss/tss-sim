function info = tss_oblique_ground(request_json, out_dir)
%   Layer:        L1
%   WP:           WP2, WP7
%   Claims:       C2
%   Status:       implemented (the PHaRLAP side of the check of tss.l1_propagation.oblique_ground)
%   Requirements: SCI-01
%
%   One-hop ground-to-ground rays through a horizontally stratified ionosphere, traced with raytrace_3d, no magnetic field,
%   no collisions, east along the equator.  The check of the study topside_bottomside_link: the same profile and the same
%   (frequency, elevation) pairs go through the Python stratified tracer, and the ground range and group path are compared.
%
%   WHAT IT READS
%     data/bridge/python/oblique_ground_request_<tag>.json   tag, profile_file, freq_mhz, elev_deg (equal lengths: one ray each)
%     data/bridge/python/<profile_file>                      alt_km, ne_m3 (header row)
%   The density at every longitude is the profile, so the ionosphere is horizontally stratified over WGS84 height.  East along
%   the equator the great circle has radius 6378.137 km, which is the radius the Python side is given for the comparison.
%
%   OUTPUT  data/bridge/matlab/oblique_ground_<tag>.csv   freq_mhz, elev_deg, label, ground_km, group_km, apogee_km
%     label 1 returned to the ground, -2 penetrated, -3 left the grid, -4 too many points.

narginchk(1, 2);
t_start = tic;
req = jsondecode(fileread(request_json));
tag = req.tag;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
if nargin < 2 || isempty(out_dir), out_dir = fullfile(repo, 'data', 'bridge', 'matlab'); end
if ~isfolder(out_dir), mkdir(out_dir); end
P = readmatrix(fullfile(fileparts(request_json), req.profile_file), 'NumHeaderLines', 1);
alt_km = P(:, 1); ne_m3 = P(:, 2);
freqs = req.freq_mhz(:)'; elevs = req.elev_deg(:)';
if numel(freqs) ~= numel(elevs), error('tss_oblique_ground:request', 'freq_mhz and elev_deg must have one entry per ray'); end
tol = [1e-9, 0.01, 2];
if isfield(req, 'tol'), tol = req.tol(:)'; end

dh = 1.5; num_ht = 401; heights = dh * (0:num_ht-1);              % 0 to 600 km
ne_h = interp1(alt_km, ne_m3, heights, 'linear', 0);
ne_h(heights < min(alt_km)) = 0;
lon_inc = 0.1; n_lon = 451;                                          % 0 to 45 degrees of longitude, about 5000 km
lat_inc = 0.25; n_lat = 3;
en = zeros(n_lat, n_lon, num_ht);
for k = 1:num_ht
    en(:, :, k) = ne_h(k) * 1e-6;                                    % per cm^3
end
nu = zeros(size(en));
igp = [-lat_inc, lat_inc, n_lat, 0, lon_inc, n_lon, 0, dh, num_ht];
B_ht_inc = 20; n_bht = round(600 / B_ht_inc) + 1;
n_blon = ceil((n_lon - 1) * lon_inc / 0.5) + 1;
ggp = [-2 * lat_inc, 0.5, 3, 0, 0.5, n_blon, 0, B_ht_inc, n_bht];
Bx = zeros(3, n_blon, n_bht); By = Bx; Bz = Bx;

n = numel(freqs);
[rd, ~, ~] = raytrace_3d(0, 0, 0, elevs, 90 * ones(1, n), freqs, 0, 1, tol, en, en, nu, igp, Bx, By, Bz, ggp);
rows = nan(n, 6);
for k = 1:n
    lab = rd(k).ray_label(1);
    gr = NaN; grp = NaN; ap = NaN;
    if lab == 1
        gr = rd(k).ground_range(1); grp = rd(k).group_range(1);
    end
    ap = rd(k).apogee(1);
    rows(k, :) = [freqs(k), elevs(k), lab, gr, grp, ap];
end
out_csv = fullfile(out_dir, ['oblique_ground_' tag '.csv']);
fid = fopen(out_csv, 'w');
fprintf(fid, 'freq_mhz,elev_deg,label,ground_km,group_km,apogee_km\n');
fprintf(fid, '%.6f,%.6f,%d,%.6f,%.6f,%.6f\n', rows.');
fclose(fid);
info = struct('file', out_csv, 'tag', tag, 'n_rays', n, 'elapsed_s', toc(t_start));
fid = fopen(fullfile(out_dir, ['oblique_ground_' tag '.json']), 'w'); fwrite(fid, jsonencode(info)); fclose(fid);
end
