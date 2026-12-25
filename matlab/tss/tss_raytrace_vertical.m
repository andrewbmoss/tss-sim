function info = tss_raytrace_vertical(request_json, out_dir)
%   Layer:        L1
%   WP:           WP2
%   Claims:       C1, C2, C3
%   Status:       implemented
%   Requirements: INS-01a, INS-01b
%
%   The PHaRLAP side of the ray-traced L1 tier (tss.l1_propagation.raytrace): vertical soundings through a
%   horizontally uniform ionosphere, in the ordinary and the extraordinary mode, traced with raytrace_3d
%   (Haselgrove equations, Appleton-Hartree index, WGS84).
%
%   WHAT IT READS
%   The Python tier writes two files, named by the same eight-character tag (docs/matlab-python-bridge.md):
%     data/bridge/python/raytrace_v2_request_<tag>.json   what to trace
%     data/bridge/python/raytrace_v2_profile_<tag>.csv    alt_km, ne_m3, nu_s, bn_t, be_t, bd_t
%   The profile is the L0 state: electron density, collision frequency and the field in local north, east and
%   down components, all against height.  The ionosphere handed to the ray tracer is that profile repeated at every
%   latitude and longitude of a small grid, and the field is rotated into the Earth-fixed axes raytrace_3d uses
%   at each node, so the horizontal structure is exactly none and the analytic tier's plane-stratified assumption
%   is the one the tracer sees.  Nothing else about the ionosphere comes from MATLAB (no IRI, no IGRF here).
%
%   WHAT IT DOES
%   Every ray is launched downward from the spacecraft with a vertical wave normal.  raytrace_3d starts a ray with a
%   wave normal of unit length, which is right outside the plasma and wrong at a spacecraft inside it, so the
%   starting state is the toolkit's own, with the wave normal's length set to the Appleton-Hartree index of the
%   mode at the spacecraft (Budden 1961, eq. 6.1, no collisions).  That is the boundary condition and not a result;
%   the path is the toolkit's.  The same step was taken in scripts/matlab/wif_pharlap_ox.m and in
%   wp6_p4_lateral_raytrace.m.  A wave whose index at the spacecraft is not positive and real is evanescent there
%   and is not traced.
%
%   For each ray the file gives
%     status        0 returned to the launch height, 1 evanescent at the spacecraft, 2 did not return (penetrating),
%                   3 the ray tracer failed or left its grid, or the X wave was asked for with no field,
%                   4 the wave at the spacecraft is on the whistler branch (index above 1), which is not traced
%     refl_height_km         lowest height of the path
%     group_range_return_km  round-trip group range at the moment the path climbs back through the launch height
%     absorption_return_db   cumulative absorption there (from the collision frequency of the profile)
%     north_refl_m, east_refl_m, north_return_m, east_return_m
%                   ground offset of the reflection point and of the return point from the origin
%   Half of the group range is the virtual range of a sounder at that height.
%
%   Inputs
%     request_json   path to the request file
%     out_dir        directory for the ray file (default data/bridge/matlab)
%
%   Outputs
%     info           struct: files, elapsed_s, tag, pharlap_version, commit
%
%   Run from MATLAB:  startup_tss; tss_raytrace_vertical('data/bridge/python/raytrace_v2_request_<tag>.json')
%
%   Nothing is tuned here.  The tolerance is the one in the request and is recorded in the sidecar.  The toolkit stops a
%   ray after 20000 path points (ray_label -4), which the tightest settings reach on a long low-density path.  Such a
%   ray is traced again with each of the request's tol_fallback settings in turn, and the last column of the ray
%   file, tol_step, says which setting gave the row (1 is the request's own tol).

narginchk(1, 2);
t_start = tic;
req = jsondecode(fileread(request_json));
tag = req.tag;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
if nargin < 2 || isempty(out_dir), out_dir = fullfile(repo, 'data', 'bridge', 'matlab'); end
if ~isfolder(out_dir), mkdir(out_dir); end
profile_path = fullfile(fileparts(request_json), req.profile_file);
P = readmatrix(profile_path, 'NumHeaderLines', 1);
alt_km = P(:, 1); ne_m3 = P(:, 2); nu_s = P(:, 3); bned = P(:, 4:6);
has_field = req.has_field && all(isfinite(bned(:)));

lat0 = req.lat_deg; lon0 = req.lon_deg; sat_ht = req.platform_alt_km;
freqs_mhz = req.freq_mhz(:)';
modes = cellstr(req.modes);
tol = req.tol(:)';
tol_ladder = {tol};                                  % the settings tried in turn for a ray that runs out of path points
if isfield(req, 'tol_fallback') && ~isempty(req.tol_fallback)
    fb = req.tol_fallback;
    if isnumeric(fb), fb = num2cell(fb, 2); end
    for q = 1:numel(fb), tol_ladder{end+1} = fb{q}(:)'; end %#ok<AGROW>
end
dh = req.grid_step_km;

% ---- the horizontally uniform grids ----------------------------------------------------------------------------
% The toolkit wants the top of the field grid to be the top of the density grid, so both are cut at a whole number of
% 20 km field steps above the start, and the density step must divide the field step.
B_ht_inc = 20;
ht_start = max(dh * floor(max(min(alt_km), 0) / dh), 0);
if mod(B_ht_inc, dh) ~= 0, error('tss_raytrace_vertical:gridStep', 'grid_step_km %g must divide %g km', dh, B_ht_inc); end
while ceil((sat_ht + 5 * dh - ht_start) / B_ht_inc) * B_ht_inc / dh + 1 > 400
    dh = 2 * dh;                        % the toolkit's grid limit is 401 heights
    if mod(B_ht_inc, dh) ~= 0, error('tss_raytrace_vertical:gridStep', 'the grid needs a step of %g km, which does not divide %g km', dh, B_ht_inc); end
end
ht_top = ht_start + ceil((sat_ht + 5 * dh - ht_start) / B_ht_inc) * B_ht_inc;
num_ht = round((ht_top - ht_start) / dh) + 1;
heights = ht_start + dh * (0:num_ht-1);
n_ll = 13; half = (n_ll - 1) / 2; lat_inc = 0.25; lon_inc = 0.25 / cosd(lat0);
iono_grid_parms = [lat0 - half*lat_inc, lat_inc, n_ll, lon0 - half*lon_inc, lon_inc, n_ll, ht_start, dh, num_ht];

if strcmp(req.interp, 'log')
    ne_h = exp(interp1(alt_km, log(max(ne_m3, realmin)), heights, 'linear', 'extrap'));
else
    ne_h = interp1(alt_km, ne_m3, heights, 'linear');
end
ne_h(heights < min(alt_km)) = ne_m3(1);
ne_h(heights > max(alt_km)) = ne_m3(end);                 % the same flat extrapolation as tss.l1_propagation.base
nu_h = interp1(alt_km, nu_s, heights, 'linear'); nu_h(~isfinite(nu_h)) = 0;
en = repmat(reshape(ne_h * 1e-6, 1, 1, num_ht), n_ll, n_ll, 1);        % electrons per cm^3
nu_grid = repmat(reshape(nu_h, 1, 1, num_ht), n_ll, n_ll, 1);

B_inc = 0.5;
n_bll = ceil((n_ll - 1) * lat_inc / B_inc) + 1;
n_bht = round((ht_top - ht_start) / B_ht_inc) + 1;
geomag_grid_parms = [lat0 - half*lat_inc, B_inc, n_bll, lon0 - half*lon_inc, B_inc / cosd(lat0), n_bll, ht_start, B_ht_inc, n_bht];
Bx = zeros(n_bll, n_bll, n_bht); By = Bx; Bz = Bx;
if has_field
    bh = ht_start + B_ht_inc * (0:n_bht-1);
    bn_h = interp1(alt_km, bned(:, 1), bh, 'linear', 'extrap');
    be_h = interp1(alt_km, bned(:, 2), bh, 'linear', 'extrap');
    bd_h = interp1(alt_km, bned(:, 3), bh, 'linear', 'extrap');
    for i = 1:n_bll
        la = geomag_grid_parms(1) + (i-1) * geomag_grid_parms(2);
        for j = 1:n_bll
            lo = geomag_grid_parms(4) + (j-1) * geomag_grid_parms(5);
            % local north, east, up to the Earth-fixed axes at this node (checked against gen_iono_grid_3d, which
            % returns the IGRF field in these axes)
            for k = 1:n_bht
                n = bn_h(k); e = be_h(k); u = -bd_h(k);
                Bx(i, j, k) = -n*sind(la)*cosd(lo) - e*sind(lo) + u*cosd(la)*cosd(lo);
                By(i, j, k) = -n*sind(la)*sind(lo) + e*cosd(lo) + u*cosd(la)*sind(lo);
                Bz(i, j, k) =  n*cosd(la) + u*sind(la);
            end
        end
    end
end

% ---- the field and plasma at the spacecraft, for the starting index --------------------------------------------
q_e = 1.602176634e-19; m_e = 9.1093837015e-31; eps0 = 8.8541878128e-12;
ne_sat = interp1(alt_km, ne_m3, sat_ht, 'linear', ne_m3(end));
fn_sat = sqrt(ne_sat * q_e^2 / (eps0 * m_e)) / (2*pi);                 % Hz
if has_field
    bs = [interp1(alt_km, bned(:, 1), sat_ht, 'linear', 'extrap'), ...
          interp1(alt_km, bned(:, 2), sat_ht, 'linear', 'extrap'), ...
          interp1(alt_km, bned(:, 3), sat_ht, 'linear', 'extrap')];
    fh_sat = q_e * norm(bs) / (2*pi*m_e);
    theta_sat = acos(abs(bs(3)) / norm(bs));
else
    fh_sat = 0; theta_sat = 0;
end

% ---- trace ------------------------------------------------------------------------------------------------------
cols = {'ox_mode', 'freq_mhz', 'status', 'ray_label', 'refl_height_km', 'group_range_return_km', 'absorption_return_db', ...
        'north_refl_m', 'east_refl_m', 'north_return_m', 'east_return_m', 'end_height_km', 'mu_sat', 'tol_step'};
rows = [];
first = true;
for im = 1:numel(modes)
    mode_name = modes{im};
    if strcmp(mode_name, 'O'), mode = 1; elseif strcmp(mode_name, 'X'), mode = -1; else, error('tss_raytrace_vertical:mode', 'unknown mode %s', mode_name); end
    nf = numel(freqs_mhz);
    block = nan(nf, numel(cols));
    block(:, 1) = mode; block(:, 2) = freqs_mhz(:);
    if mode == -1 && ~has_field
        block(:, 3) = 3;                                                   % no field: the X wave is not defined
        rows = [rows; block]; %#ok<AGROW>
        continue
    end
    mu = nan(1, nf);
    for k = 1:nf
        mu(k) = ah_index(fn_sat / (freqs_mhz(k) * 1e6), fh_sat / (freqs_mhz(k) * 1e6), theta_sat, mode * has_field);
    end
    block(:, 13) = mu(:);
    live = find(isfinite(mu) & mu > 0);
    block(~(isfinite(mu) & mu > 0), 3) = 1;                                % evanescent at the spacecraft
    block(isfinite(mu) & mu > 1, 3) = 4;                                   % whistler branch (index above 1): not traced
    live = live(mu(live) <= 1);
    if ~isempty(live)
        fr = freqs_mhz(live); nl = numel(live);
        ox = mode * has_field;
        args = {lat0, lon0, sat_ht, -90 * ones(1, nl), zeros(1, nl), fr, ox, 1, tol};
        if first
            [~, ~, sv0] = raytrace_3d(args{:}, en, en, nu_grid, iono_grid_parms, Bx, By, Bz, geomag_grid_parms);
            first = false;
        else
            [~, ~, sv0] = raytrace_3d(args{:});
        end
        sv_in = repmat(struct(), 1, nl);
        for k = 1:nl
            fn = fieldnames(sv0(k));
            for q = 1:numel(fn), sv_in(k).(fn{q}) = sv0(k).(fn{q})(1); end
            d = [sv0(k).dir_x(1), sv0(k).dir_y(1), sv0(k).dir_z(1)];
            d = mu(live(k)) * d / norm(d);
            sv_in(k).dir_x = d(1); sv_in(k).dir_y = d(2); sv_in(k).dir_z = d(3);
        end
        pending = 1:nl;
        for step = 1:numel(tol_ladder)
            if isempty(pending), break, end
            [rd, rp, ~] = raytrace_3d(lat0, lon0, sat_ht, -90 * ones(1, numel(pending)), zeros(1, numel(pending)), fr(pending), ox, 1, ...
                                      tol_ladder{step}, sv_in(pending));
            again = false(1, numel(pending));
            for q = 1:numel(pending)
                k = pending(q);
                r = trace_row(rd(q), rp(q), lat0, lon0, sat_ht);
                block(live(k), 3:12) = r;
                block(live(k), 14) = step;
                again(q) = r(1) == 3 && r(2) == -4;                          % out of path points: try the next setting
            end
            pending = pending(again);
        end
    end
    rows = [rows; block]; %#ok<AGROW>
    fprintf('mode %s done, %.0f s\n', mode_name, toc(t_start));
end

rays_file = fullfile(out_dir, ['raytrace_v2_rays_' tag '.csv']);
fid = fopen(rays_file, 'w'); fprintf(fid, '%s\n', strjoin(cols, ',')); fclose(fid);
writematrix(rows, rays_file, 'WriteMode', 'append');

[~, commit] = system(sprintf('git -C "%s" rev-parse HEAD', repo));
side = struct('producer', 'matlab', 'script', 'matlab/tss/tss_raytrace_vertical.m', 'tag', tag, 'request', request_json, ...
              'commit', strtrim(commit), 'tol', tol, 'tol_ladder', {tol_ladder}, 'grid_step_km', dh, 'n_heights', num_ht, 'interp', req.interp, ...
              'has_field', has_field, 'lat_deg', lat0, 'lon_deg', lon0, 'platform_alt_km', sat_ht, ...
              'group_range', 'round trip, to the moment the path climbs back through the launch height', ...
              'status_codes', '0 returned, 1 evanescent at the spacecraft, 2 did not return, 3 failed or no field, 4 whistler branch, not traced', ...
              'elapsed_s', toc(t_start));
side.pharlap_version = pharlap_release();
fid = fopen([rays_file(1:end-4) '.json'], 'w'); fwrite(fid, jsonencode(side, 'PrettyPrint', true)); fclose(fid);
info = struct('files', rays_file, 'elapsed_s', toc(t_start), 'tag', tag, 'pharlap_version', side.pharlap_version, 'commit', side.commit);
fprintf('wrote %s (%.0f s)\n', rays_file, info.elapsed_s);
end

function r = trace_row(rd, rp, lat0, lon0, sat_ht)
% One traced ray as the ten columns status .. end_height_km of the ray file.  A ray that comes back up through the
% launch height has returned whatever the tracer did with it afterwards (it normally leaves the grid at the top).
r = nan(1, 10);
h = rp.height; gr = rp.group_range; la = rp.lat; lo = rp.lon; ab = rp.absorption;                      % cumulative along the path, dB (PHaRLAP 4.7.4 names it absorption)
if isempty(h) || numel(h) < 3
    r(1) = 3; return
end
r(2) = rd.ray_label(1);
r(10) = h(end);
[hmin, imn] = min(h);
[rng, az] = latlon2raz(la(imn), lo(imn), lat0, lon0, 'wgs84');
j = find(h(imn:end) >= sat_ht, 1) + imn - 1;
if isempty(j) || j == imn || imn == 1
    if rd.ray_label(1) <= -3, r(1) = 3; else, r(1) = 2; end              % failed, or never turned back
    r(3) = hmin; r(6) = rng * cosd(az); r(7) = rng * sind(az);
    return
end
w = (sat_ht - h(j-1)) / (h(j) - h(j-1));
la_r = la(j-1) + w * (la(j) - la(j-1)); lo_r = lo(j-1) + w * (lo(j) - lo(j-1));
[rng_r, az_r] = latlon2raz(la_r, lo_r, lat0, lon0, 'wgs84');
if ~(gr(j) > 0) || ~isfinite(gr(j)), r(1) = 3; return, end
r(1) = 0;
r(3) = hmin;
r(4) = gr(j-1) + w * (gr(j) - gr(j-1));
r(5) = ab(j-1) + w * (ab(j) - ab(j-1));
r(6) = rng * cosd(az); r(7) = rng * sind(az);
r(8) = rng_r * cosd(az_r); r(9) = rng_r * sind(az_r);
end

function mu = ah_index(x_sqrt, y, theta, mode)
% Appleton-Hartree index without collisions (Budden 1961, eq. 6.1); mode 1 ordinary, -1 extraordinary, 0 no field.
% NaN when the wave is evanescent (mu^2 not positive).
x = x_sqrt^2;
if mode == 0
    m2 = 1 - x;
else
    yt2 = (y*sin(theta))^2; yl2 = (y*cos(theta))^2;
    root = sqrt(yt2^2/(4*(1-x)^2) + yl2);
    m2 = 1 - x / (1 - yt2/(2*(1-x)) + mode*root);
end
if ~isfinite(m2) || m2 <= 0, mu = NaN; else, mu = sqrt(m2); end
end

function v = pharlap_release()
% The first line of the toolkit's RELEASE_NOTES.txt.  The toolkit's own pharlap_version.m looks for it with a
% forward-slash path and returns '%' on Windows, so the file is found here from the folder that holds pharlap.m.
v = 'unknown';
try
    root = fileparts(fileparts(fileparts(which('pharlap'))));
    fid = fopen(fullfile(root, 'RELEASE_NOTES.txt'));
    if fid > 0
        line = strtrim(fgetl(fid)); fclose(fid);
        if ischar(line) && ~isempty(line), v = line; end
    end
    [~, folder] = fileparts(root);
    v = sprintf('%s (%s)', v, folder);
catch
end
end
