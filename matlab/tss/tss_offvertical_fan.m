function info = tss_offvertical_fan(request_json, out_dir)
%   Layer:        L1
%   WP:           WP2, WP10
%   Claims:       C2
%   Status:       implemented (A2 of the oblique-echo plan; the wall echo of one spacecraft, field-free, ordinary mode)
%   Requirements: SCI-25, INS-16
%
%   The PHaRLAP side of the A2 check of tss.l1_propagation.offvertical: the echo of a planar bubble wall found by tracing
%   a fan of rays from the spacecraft with raytrace_3d and homing on the ray that comes back to the spacecraft.
%
%   WHAT IT READS
%     data/bridge/python/offvertical_fan_request_<tag>.json   what to trace
%     data/bridge/python/offvertical_fan_profile_<tag>.csv    alt_km, ne_m3: the L0 profile INSIDE the depletion
%   Each structure is a vertical wall at distance_km east of the spacecraft, measured at the spacecraft's height: the density at every height is the profile
%   times (1 + (ratio - 1) g(x)), g the normalised tanh step of tss.l1_propagation.offvertical (0 at the spacecraft, 1
%   far beyond the wall, scale length scale_length_km).  Unlike the A1 model, the density therefore keeps its vertical
%   gradient, which bends the rays; that difference is what this check measures.  There is no magnetic field and no
%   collision frequency, so the wave is the ordinary mode of a cold plasma and the path is group path only.
%
%   WHAT IT DOES
%   For every structure and every frequency the rays are launched east from the spacecraft over a fan of elevations
%   (el_min_deg to el_max_deg in el_step_deg steps).  Each ray starts with the wave normal's length set to the plasma
%   index at the spacecraft, as in tss_raytrace_vertical (a boundary condition, not a result).  A ray returns when its
%   path crosses the spacecraft's longitude westward after its easternmost point; the height there minus the
%   spacecraft height is its miss.  The echo is the root of miss(elevation) with the shortest group range, refined by
%   bisection to 0.05 km.  No ray crossing zero means no echo at that frequency.
%
%   OUTPUT  data/bridge/matlab/offvertical_fan_<tag>.csv, one row per structure and frequency:
%     structure_id, freq_mhz, status, el_deg, group_range_km, one_way_km, east_turn_km, miss_km, n_rays, n_roots
%   status 0 homed, 1 no ray returns to the spacecraft's height (no echo), 2 the toolkit failed.
%   group_range_km is the round-trip group path, one_way_km half of it (the virtual range of a sounder).
%
%   Run from MATLAB:  startup_tss; tss_offvertical_fan('data/bridge/python/offvertical_fan_request_<tag>.json')
%   Nothing is tuned here.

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

lat0 = req.lat_deg; lon0 = req.lon_deg; sat_ht = req.platform_alt_km;
freqs_mhz = req.freq_mhz(:)';
tol = req.tol(:)';
el_grid = req.el_min_deg : req.el_step_deg : req.el_max_deg;
structs = req.structures;
if ~isstruct(structs), error('tss_offvertical_fan:request', 'structures must be a list of objects'); end

dh = req.grid_step_km; B_ht_inc = 20;
ht_start = dh * floor(max(min(alt_km), 0) / dh);
ht_top = ht_start + ceil((sat_ht + req.headroom_km - ht_start) / B_ht_inc) * B_ht_inc;
num_ht = round((ht_top - ht_start) / dh) + 1;
if num_ht > 400, error('tss_offvertical_fan:grid', 'the height grid needs %d points, the toolkit allows 401', num_ht); end
heights = ht_start + dh * (0:num_ht-1);
ne_h = exp(interp1(alt_km, log(max(ne_m3, realmin)), heights, 'linear', 'extrap'));
ne_h(heights < min(alt_km)) = ne_m3(1);
ne_h(heights > max(alt_km)) = ne_m3(end);
ne_sat = interp1(alt_km, ne_m3, sat_ht, 'linear', ne_m3(end));
q_e = 1.602176634e-19; m_e = 9.1093837015e-31; eps0 = 8.8541878128e-12;
fn_sat_mhz = sqrt(ne_sat * q_e^2 / (eps0 * m_e)) / (2*pi) / 1e6;

lat_inc = 0.25; n_lat = 5;
lon_inc = 0.05 / cosd(lat0);                       % about 5.5 km east-west at the equator at the spacecraft's height
% The wall is a plane of constant longitude, so its distance from the spacecraft grows with height.  D is the distance at
% the spacecraft's height, which is what tss.l1_propagation.offvertical means by it, so kilometres of longitude are taken
% at the radius of the spacecraft and not of the ground (an earlier version used 111.195 km per degree, which put the
% wall 7.9 percent too far at 500 km and made every range 8 percent long).
km_per_deg_lon = (6371.0 + sat_ht) * pi / 180 * cosd(lat0);
rows = [];
for si = 1:numel(structs)
    S = structs(si);
    D = S.distance_km; L = S.scale_length_km; ratio = S.ratio;
    half_km = D + 10 * L + req.beyond_km;
    half = ceil(half_km / (lon_inc * km_per_deg_lon));
    n_lon = 2 * half + 1;
    lons = lon0 + lon_inc * (-half:half);
    xe = (lons - lon0) * km_per_deg_lon;
    t0 = tanh(-D / L);
    g = (tanh((xe - D) / L) - t0) / (1 - t0);
    en = zeros(n_lat, n_lon, num_ht);
    for k = 1:num_ht
        en(:, :, k) = repmat(ne_h(k) * 1e-6 * (1 + (ratio - 1) * g), n_lat, 1);
    end
    nu_grid = zeros(size(en));
    iono_grid_parms = [lat0 - 2*lat_inc, lat_inc, n_lat, lons(1), lon_inc, n_lon, ht_start, dh, num_ht];
    n_bht = round((ht_top - ht_start) / B_ht_inc) + 1;
    n_blon = ceil((n_lon - 1) * lon_inc / 0.5) + 1;
    geomag_grid_parms = [lat0 - 2*lat_inc, 0.5, 3, lons(1), 0.5, n_blon, ht_start, B_ht_inc, n_bht];
    Bx = zeros(3, n_blon, n_bht); By = Bx; Bz = Bx;

    for fi = 1:numel(freqs_mhz)
        f = freqs_mhz(fi);
        if f <= fn_sat_mhz
            rows(end+1, :) = [si, f, 1, NaN, NaN, NaN, NaN, NaN, 0, 0]; %#ok<AGROW>
            continue
        end
        mu = sqrt(1 - (fn_sat_mhz / f)^2);
        trace = @(el) trace_returns(el, f, mu, lat0, lon0, sat_ht, tol, en, nu_grid, iono_grid_parms, ...
                                    Bx, By, Bz, geomag_grid_parms);
        [miss, gr, eturn] = trace(el_grid);
        n_rays = numel(el_grid); status = 1;
        ok = find(isfinite(miss));
        best = struct('el', NaN, 'gr', NaN, 'turn', NaN, 'miss', NaN); n_roots = 0;
        for q = 1:numel(ok) - 1
            i1 = ok(q); i2 = ok(q + 1);
            if i2 ~= i1 + 1 || miss(i1) * miss(i2) > 0, continue, end
            n_roots = n_roots + 1;
            a = el_grid(i1); b = el_grid(i2); ma = miss(i1); mb = miss(i2);
            ga = gr(i1); gb = gr(i2); ta = eturn(i1); tb = eturn(i2);
            for it = 1:30
                c = 0.5 * (a + b);
                [mc, gc, tc] = trace(c); n_rays = n_rays + 1;
                if ~isfinite(mc), break, end
                if ma * mc <= 0, b = c; mb = mc; gb = gc; tb = tc; else, a = c; ma = mc; ga = gc; ta = tc; end
                if min(abs(ma), abs(mb)) < 0.05, break, end
            end
            if abs(ma) <= abs(mb), cand = [a, ga, ta, ma]; else, cand = [b, gb, tb, mb]; end
            if abs(cand(4)) < 0.5 && (isnan(best.gr) || cand(2) < best.gr)
                best = struct('el', cand(1), 'gr', cand(2), 'turn', cand(3), 'miss', cand(4)); status = 0;
            end
        end
        rows(end+1, :) = [si, f, status, best.el, best.gr, best.gr / 2, best.turn, best.miss, n_rays, n_roots]; %#ok<AGROW>
    end
end

ids = {structs.id};
out_csv = fullfile(out_dir, ['offvertical_fan_' tag '.csv']);
fid = fopen(out_csv, 'w');
fprintf(fid, 'structure_id,freq_mhz,status,el_deg,group_range_km,one_way_km,east_turn_km,miss_km,n_rays,n_roots\n');
for r = 1:size(rows, 1)
    fprintf(fid, '%s,%.6f,%d,%.6f,%.6f,%.6f,%.6f,%.6f,%d,%d\n', ids{rows(r, 1)}, rows(r, 2), rows(r, 3), rows(r, 4), ...
            rows(r, 5), rows(r, 6), rows(r, 7), rows(r, 8), rows(r, 9), rows(r, 10));
end
fclose(fid);

info = struct('file', out_csv, 'tag', tag, 'elapsed_s', toc(t_start), 'n_rows', size(rows, 1), ...
              'fn_sat_mhz', fn_sat_mhz, 'pharlap_version', pharlap_version_string());
side = fullfile(out_dir, ['offvertical_fan_' tag '.json']);
fid = fopen(side, 'w'); fwrite(fid, jsonencode(info)); fclose(fid);
end

function [miss, gr, eturn] = trace_returns(el, f, mu, lat0, lon0, sat_ht, tol, en, nu_grid, igp, Bx, By, Bz, ggp)
% Miss (km, height at the westward crossing of the launch longitude minus the launch height), the round-trip group
% range there (km) and the easternmost excursion (km) of each ray of the fan.  NaN where the ray does not return.
n = numel(el);
miss = nan(1, n); gr = nan(1, n); eturn = nan(1, n);
[~, ~, sv0] = raytrace_3d(lat0, lon0, sat_ht, el, 90 * ones(1, n), f * ones(1, n), 0, 1, tol, en, en, nu_grid, igp, Bx, By, Bz, ggp);
sv_in = repmat(struct(), 1, n);
for k = 1:n
    names = fieldnames(sv0(k));
    for q = 1:numel(names), sv_in(k).(names{q}) = sv0(k).(names{q})(1); end
    d = [sv0(k).dir_x(1), sv0(k).dir_y(1), sv0(k).dir_z(1)];
    d = mu * d / norm(d);                          % wave normal of length equal to the plasma index at the spacecraft
    sv_in(k).dir_x = d(1); sv_in(k).dir_y = d(2); sv_in(k).dir_z = d(3);
end
[~, rp, ~] = raytrace_3d(lat0, lon0, sat_ht, el, 90 * ones(1, n), f * ones(1, n), 0, 1, tol, sv_in);
km_per_deg_lon = (6371.0 + sat_ht) * pi / 180 * cosd(lat0);
for k = 1:n
    lo = rp(k).lon;
    if numel(lo) < 5, continue, end
    [lmax, im] = max(lo);
    if im >= numel(lo) || lmax - lon0 < 0.02, continue, end
    j = find(lo(im:end) <= lon0, 1);
    if isempty(j), continue, end
    j = im + j - 1;
    w = (lo(j-1) - lon0) / (lo(j-1) - lo(j));
    miss(k) = rp(k).height(j-1) + w * (rp(k).height(j) - rp(k).height(j-1)) - sat_ht;
    gr(k) = rp(k).group_range(j-1) + w * (rp(k).group_range(j) - rp(k).group_range(j-1));
    eturn(k) = (lmax - lon0) * km_per_deg_lon;
end
end

function s = pharlap_version_string()
s = 'unknown';
try
    v = pharlap_version(); s = char(v);
catch
end
end
