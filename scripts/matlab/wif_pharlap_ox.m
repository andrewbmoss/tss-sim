function info = wif_pharlap_ox(out_dir, varargin)
%   Layer:        L1
%   WP:           WP6
%   Claims:       C2
%   Status:       exploratory
%   Requirements: SCI-01
%
%   Does the Python forward model (tss.l4_retrieval.whole_fit.forward_range_profile_m) reproduce the group range of the ordinary and
%   extraordinary waves that PHaRLAP's magneto-ionic 3-D ray trace (raytrace_3d, Haselgrove equations) gives for a known profile?
%
%   A ray is launched downward from the spacecraft (ISIS-2 apogee, 1400 km by default) with a vertical wave normal, through a known
%   alpha-Chapman layer that is the same at every latitude and longitude, in the IGRF-2020 field of PHaRLAP, in O and in X.  Many
%   frequencies are traced, from the plasma frequency where the gyrofrequency is about the wave frequency up to 0.95 of foF2, so that
%   f_H/f runs from above 0.7 to below 0.3.  The group range is that of the path from the launch to the moment the ray climbs back
%   through the launch height (the round trip, PHaRLAP's group_range at that point); half of it is the virtual range of a sounder at
%   that height.  The same starting state as wp6_p4_lateral_raytrace.m is used (the toolkit's downward ray with the wave normal's
%   length set to the Appleton-Hartree index of the mode at the spacecraft).  Nothing is tuned.
%
%   Inputs
%     out_dir       directory for the CSV files and the sidecar
%     'LatLon'      [lat lon], default [45 0]
%     'UT'          [year month day hour minute], default [2026 3 21 12 0]
%     'SatAltKm'    default 1400
%     'FoF2'        MHz, default 3.5
%     'HmKm'        default 300
%     'ScaleKm'     default 70 (alpha-Chapman scale height above and below the peak)
%     'N'           frequencies per mode, default 24
%     'FMin'        lowest plasma frequency of the levels, MHz, default 1.3 (0.8 reaches f_H/f above 1 at the lowest O frequencies)
%     'Tag'         file name discriminator, default 'chapman_f3p5_h300'
%
%   Files (out_dir/wif_pharlap_ox_<what>_<tag>.csv)
%     profile   alt_km, ne_m3, bn_t, be_t, bd_t at the origin
%     rays      one row per mode and frequency, see the header row
%
%   Run from MATLAB:  run('matlab/startup_tss.m'); wif_pharlap_ox(tss_repo_root('data','bridge','matlab'))

p = inputParser;
addParameter(p, 'LatLon', [45 0]);
addParameter(p, 'UT', [2026 3 21 12 0]);
addParameter(p, 'SatAltKm', 1400);
addParameter(p, 'FoF2', 3.5);
addParameter(p, 'HmKm', 300);
addParameter(p, 'ScaleKm', 70);
addParameter(p, 'N', 24);
addParameter(p, 'FMin', 1.3);
addParameter(p, 'Tag', 'chapman_f3p5_h300');
parse(p, varargin{:});
o = p.Results;

if ~isfolder(out_dir), mkdir(out_dir); end
t_start = tic;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
addpath(fullfile(repo, 'matlab')); startup_tss;

Q_E = 1.602176634e-19; M_E = 9.1093837015e-31;
fce_of_b = @(b) Q_E * b / (2 * pi * M_E);          % Hz
pfsq_to_ne = 1 / 80.6163849431291e-12;             % ne [m^-3] = pf [MHz]^2 / 80.616e-12

ht_start = 80; ht_inc = 5; num_ht = 285;           % 80 to 1500 km
heights = ht_start + ht_inc * (0:num_ht-1);
sat_ht = o.SatAltKm;
tol = [1e-8 0.01 5];
lat0 = o.LatLon(1); lon0 = o.LatLon(2);

n_ll = 13; half = (n_ll - 1) / 2;
lat_inc = 0.25; lon_inc = 0.25 / cosd(lat0);
iono_grid_parms = [lat0 - half*lat_inc, lat_inc, n_ll, lon0 - half*lon_inc, lon_inc, n_ll, ht_start, ht_inc, num_ht];
B_lat_inc = 0.5; B_lon_inc = 0.5 / cosd(lat0); B_ht_inc = 20;
geomag_grid_parms = [lat0 - half*lat_inc, B_lat_inc, ceil((n_ll-1)*lat_inc/B_lat_inc)+1, ...
                     lon0 - half*lon_inc, B_lon_inc, ceil((n_ll-1)*lon_inc/B_lon_inc)+1, ...
                     ht_start, B_ht_inc, ceil((num_ht-1)*ht_inc/B_ht_inc)+1];
[~, ~, ~, Bx, By, Bz] = gen_iono_grid_3d(o.UT, 105, iono_grid_parms, geomag_grid_parms, 0);

% the known profile: alpha-Chapman, the same everywhere
nm_cm3 = o.FoF2^2 / 80.6164e-6;                    % electrons / cm^3
z = (heights - o.HmKm) / o.ScaleKm;
ne_cm3 = nm_cm3 * exp(0.5 * (1 - z - exp(-z)));
pf0 = sqrt(ne_cm3 * 80.6164e-6);                   % MHz
en = repmat(reshape(ne_cm3, 1, 1, num_ht), n_ll, n_ll, 1);
zero_nu = zeros(size(en));
ne0 = pf0.^2 * pfsq_to_ne;

bned = zeros(num_ht, 3);
for k = 1:num_ht
    b = igrf2020(lat0, lon0, o.UT, heights(k));
    bned(k, :) = b(1:3);
end
fh_mhz = arrayfun(@(k) fce_of_b(norm(bned(k, :))) / 1e6, 1:num_ht);

i_sat = round((sat_ht - ht_start) / ht_inc) + 1;
pf_sat = pf0(i_sat);
fce_sat = fh_mhz(i_sat);
cos_th = bned(i_sat, 3) / norm(bned(i_sat, :));

% sounding frequencies: plasma-frequency levels of the cutoff from just above the spacecraft's to 0.95 foF2 (a plasma frequency that is
% reached on the topside only, from the peak up), O at f = f_N, X at the f where f_N^2 = f (f - f_H) at the height of that level
ipk = find(heights >= o.HmKm, 1);
top = ipk:i_sat;
f_p = linspace(max(pf_sat * 1.02, o.FMin), 0.95 * o.FoF2, o.N);
f_o = f_p;
f_x = zeros(size(f_p));
for k = 1:numel(f_p)
    h_k = interp1(pf0(top), heights(top), f_p(k));
    fh_k = interp1(heights, fh_mhz, h_k);
    f_x(k) = fh_k/2 + sqrt((fh_k/2)^2 + f_p(k)^2);
end

rows = {};
first = true;
for mode = [1 -1]
    if mode == 1, fr = f_o; else, fr = f_x; end
    nf = numel(fr);
    args = {lat0, lon0, sat_ht, -90 * ones(1, nf), zeros(1, nf), fr, mode, 1, tol};
    if first
        [~, ~, sv0] = raytrace_3d(args{:}, en, en, zero_nu, iono_grid_parms, Bx, By, Bz, geomag_grid_parms);
        first = false;
    else
        [~, ~, sv0] = raytrace_3d(args{:});
    end
    sv_in = repmat(struct(), 1, nf);
    for k = 1:nf
        fn = fieldnames(sv0(k));
        for q = 1:numel(fn), sv_in(k).(fn{q}) = sv0(k).(fn{q})(1); end
        mu = ah_index(pf_sat / fr(k), fce_sat / fr(k), acos(cos_th), mode);
        d = [sv0(k).dir_x(1), sv0(k).dir_y(1), sv0(k).dir_z(1)];
        d = mu * d / norm(d);
        sv_in(k).dir_x = d(1); sv_in(k).dir_y = d(2); sv_in(k).dir_z = d(3);
    end
    [rd, rp, ~] = raytrace_3d(lat0, lon0, sat_ht, -90 * ones(1, nf), zeros(1, nf), fr, mode, 1, tol, sv_in);
    for k = 1:nf
        h = rp(k).height; gr = rp(k).group_range; la = rp(k).lat; lo_ = rp(k).lon;
        [~, im] = min(h);
        [rng, az] = latlon2raz(la(im), lo_(im), lat0, lon0, 'wgs84');
        j = find(h(im:end) >= sat_ht, 1) + im - 1;
        if isempty(j) || j == im
            g_ret = NaN; rn = NaN; re = NaN;
        else
            w = (sat_ht - h(j-1)) / (h(j) - h(j-1));
            g_ret = gr(j-1) + w * (gr(j) - gr(j-1));
            [rng_r, az_r] = latlon2raz(la(j-1) + w*(la(j)-la(j-1)), lo_(j-1) + w*(lo_(j)-lo_(j-1)), lat0, lon0, 'wgs84');
            rn = rng_r * cosd(az_r); re = rng_r * sind(az_r);
        end
        fh_r = interp1(heights, fh_mhz, h(im));
        rows{end+1} = [mode, fr(k), f_p(k), rd(k).ray_label(1), h(im), fh_r / fr(k), rng * cosd(az), rng * sind(az), ...
                       g_ret, rd(k).group_range(1), h(end), rn, re]; %#ok<AGROW>
    end
    fprintf('mode %d done, %.0f s\n', mode, toc(t_start));
end

M = vertcat(rows{:});
P = [heights(:), ne0(:), bned];
files = struct();
files.profile = fullfile(out_dir, ['wif_pharlap_ox_profile_' o.Tag '.csv']);
files.rays    = fullfile(out_dir, ['wif_pharlap_ox_rays_' o.Tag '.csv']);
write_csv(files.profile, {'alt_km', 'ne_m3', 'bn_t', 'be_t', 'bd_t'}, P);
write_csv(files.rays, {'ox_mode', 'freq_mhz', 'plasma_freq_mhz', 'ray_label', 'refl_height_km', 'y_at_refl', 'north_m', 'east_m', ...
                        'group_range_return_km', 'group_range_end_km', 'end_height_km', 'return_north_m', 'return_east_m'}, M);
[~, commit] = system(sprintf('git -C "%s" rev-parse HEAD', repo));
info = struct('files', files, 'elapsed_s', toc(t_start), 'commit', strtrim(commit));
try, info.pharlap_version = pharlap_version; catch, info.pharlap_version = 'unknown'; end
side = struct('producer', 'matlab', 'script', 'scripts/matlab/wif_pharlap_ox.m', 'commit', info.commit, 'lat_lon', o.LatLon, ...
              'UT', o.UT, 'sat_alt_km', sat_ht, 'fof2_mhz', o.FoF2, 'hm_km', o.HmKm, 'scale_km', o.ScaleKm, 'tol', tol, ...
              'pharlap_version', info.pharlap_version, 'profile', 'alpha-Chapman, homogeneous', 'field', 'igrf2020', ...
              'group_range', 'round trip to the moment the ray climbs back through the launch height');
for f = {files.profile, files.rays}
    fid = fopen([f{1}(1:end-4) '.json'], 'w'); fwrite(fid, jsonencode(side, 'PrettyPrint', true)); fclose(fid);
end
fprintf('wrote %s\n      %s\n', files.profile, files.rays);
end

function mu = ah_index(x_sqrt, y, theta, mode)
% Appleton-Hartree index without collisions (Budden 1961, eq. 6.1); mode 1 ordinary, -1 extraordinary.
x = x_sqrt^2;
yt2 = (y*sin(theta))^2; yl2 = (y*cos(theta))^2;
root = sqrt(yt2^2/(4*(1-x)^2) + yl2);
m2 = 1 - x / (1 - yt2/(2*(1-x)) + mode*root);
if m2 <= 0, error('wif_pharlap_ox:evanescent', 'the wave is evanescent at the spacecraft (mu^2 = %g)', m2); end
mu = sqrt(m2);
end

function write_csv(path, header, M)
fid = fopen(path, 'w');
fprintf(fid, '%s\n', strjoin(header, ','));
fclose(fid);
writematrix(M, path, 'WriteMode', 'append');
end
