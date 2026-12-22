function info = wp6_p4_lateral_raytrace(out_dir, varargin)
%   Layer:        L1
%   WP:           WP6
%   Claims:       C2
%   Status:       implemented
%   Requirements: SCI-07, SCI-09
%
%   WP6 Phase 4 spot check: where the reflection point of a vertical sounding lies, from PHaRLAP's 3-D
%   magneto-ionic ray trace (raytrace_3d, Haselgrove equations), for comparison with the analytic offset of
%   tss.l1_propagation.magnetoionic.lateral_offset_m (Budden 1961, eq. 13.44).
%
%   A ray is launched DOWNWARD from the spacecraft height with a vertical wave normal, in O and in X mode,
%   through an IRI-2020 ionosphere and an IGRF-2020 field.  The reflection point is the lowest point of the path.
%
%   raytrace_3d starts a ray with a wave normal of unit length, which is right for a ray that starts in free
%   space and wrong at a spacecraft inside the plasma (the refractive index there is below 1, and a ray started
%   with the wrong length reflects in the wrong place or not at all).  So the starting state is the one the
%   toolkit builds for a downward ray at the spacecraft, with the wave normal's length set to the refractive
%   index of the requested mode there: the Appleton-Hartree value for the density and field at the spacecraft
%   (Budden 1961, eq. 6.1 without collisions).  That is the only input from outside the toolkit, and it is the
%   boundary condition, not the result; the path is the toolkit's.  Each case is traced twice: through the 3-D IRI grid ("iri3d", with IRI's own horizontal
%   gradients) and through a grid in which the profile at the origin is repeated at every latitude and longitude
%   ("homogeneous", the field still varying as IGRF says), which isolates the deviation of the ray from IRI's
%   gradients.
%
%   Inputs
%     out_dir        directory for the CSV files and the sidecar (created if absent); by the bridge rules
%                    data/bridge/matlab/ (docs/matlab-python-bridge.md)
%     'Cases'        N-by-2 [lat_deg lon_deg].  Default [15 0; 45 0; 70 0] (low, mid and high latitude)
%     'UT'           [year month day hour minute].  Default [2026 3 21 12 0]
%     'R12'          Default 105
%     'SatAltKm'     Default 500
%     'Fractions'    sounding plasma frequencies (the cutoff level of each ray), as fractions of the way from the
%                    plasma frequency at the spacecraft to 0.97 foF2.  Default [0.15 0.4 0.65 0.9]
%     'Tag'          file name discriminator.  Default 'iri2020_r12-105'
%
%   Outputs
%     info           struct: files written, elapsed_s, pharlap_root, commit
%
%   Files (data/bridge/matlab/wp6p4_lateral_<what>_<tag>.csv, each with a .json sidecar)
%     profile   alt_km, ne_m3, bn_t, be_t, bd_t at the origin of each case (what the analytic side integrates)
%     rays      one row per case, variant, mode and frequency (see the header row)
%
%   The rule of the bridge applies: nothing is tuned here.  The ray tracer's tolerance is the tightest the
%   toolkit suggests (tol = 1e-8, steps 0.01 to 5 km).
%
%   Run from MATLAB:  run('matlab/startup_tss.m'); wp6_p4_lateral_raytrace(tss_repo_root('data','bridge','matlab'))

p = inputParser;
addParameter(p, 'Cases', [15 0; 45 0; 70 0]);
addParameter(p, 'UT', [2026 3 21 12 0]);
addParameter(p, 'R12', 105);
addParameter(p, 'SatAltKm', 500);
addParameter(p, 'Fractions', [0.15 0.4 0.65 0.9]);
addParameter(p, 'Tag', 'iri2020_r12-105');
parse(p, varargin{:});
o = p.Results;

if ~isfolder(out_dir), mkdir(out_dir); end
t_start = tic;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
addpath(fullfile(repo, 'matlab')); startup_tss;

pfsq_to_ne = 1 / 80.6163849431291e-12;     % ne [m^-3] = pf [MHz]^2 / 80.616e-12
Q_E = 1.602176634e-19; M_E = 9.1093837015e-31;
fce_of_b = @(b) Q_E * b / (2 * pi * M_E);  % Hz

ht_start = 80; ht_inc = 2; num_ht = 261;     % 80 to 600 km
heights = ht_start + ht_inc * (0:num_ht-1);
sat_ht = o.SatAltKm;
tol = [1e-8 0.01 5];

rows = {};
prof_rows = {};
for c = 1:size(o.Cases, 1)
    lat0 = o.Cases(c, 1); lon0 = o.Cases(c, 2);
    case_name = sprintf('lat%02d', round(lat0));

    % --- grids: 13 x 13 about the origin, about 28 km a step ---
    n_ll = 13; half = (n_ll - 1) / 2;
    lat_inc = 0.25; lon_inc = 0.25 / cosd(lat0);
    iono_grid_parms = [lat0 - half*lat_inc, lat_inc, n_ll, lon0 - half*lon_inc, lon_inc, n_ll, ht_start, ht_inc, num_ht];
    B_lat_inc = 0.5; B_lon_inc = 0.5 / cosd(lat0); B_ht_inc = 20;
    geomag_grid_parms = [lat0 - half*lat_inc, B_lat_inc, ceil((n_ll-1)*lat_inc/B_lat_inc)+1, ...
                         lon0 - half*lon_inc, B_lon_inc, ceil((n_ll-1)*lon_inc/B_lon_inc)+1, ...
                         ht_start, B_ht_inc, ceil((num_ht-1)*ht_inc/B_ht_inc)+1];
    [pf, pf5, ~, Bx, By, Bz] = gen_iono_grid_3d(o.UT, o.R12, iono_grid_parms, geomag_grid_parms, 0);
    zero_nu = zeros(size(pf));
    en_iri = pf.^2 / 80.6164e-6;                % electrons / cm^3, as the toolkit's examples

    % --- the profile at the origin node, and the field there (what the analytic side integrates) ---
    ic = half + 1;
    pf0 = squeeze(pf(ic, ic, :));
    ne0 = pf0.^2 * pfsq_to_ne;                  % m^-3
    bned = zeros(num_ht, 3);
    for k = 1:num_ht
        b = igrf2020(lat0, lon0, o.UT, heights(k));
        bned(k, :) = b(1:3);
    end
    prof_rows{end+1} = [repmat(c, num_ht, 1), heights(:), ne0(:), bned]; %#ok<AGROW>
    fof2 = max(pf0);                            % MHz
    en_hom = repmat(reshape(pf0.^2 / 80.6164e-6, 1, 1, num_ht), n_ll, n_ll, 1);

    % --- sounding frequencies: O at fractions of foF2; X at the frequency whose X cutoff is that plasma frequency ---
    [~, ih] = max(pf0);
    fce_ref = fce_of_b(norm(bned(ih, :))) / 1e6;       % MHz at the F2 peak
    i_sat = round((sat_ht - ht_start) / ht_inc) + 1;
    pf_sat = pf0(i_sat);
    f_p = pf_sat + o.Fractions * (0.97 * fof2 - pf_sat);   % plasma frequencies of the cutoff levels, MHz
    f_o = f_p;
    f_x = fce_ref/2 + sqrt((fce_ref/2)^2 + f_p.^2);
    b_sat = bned(i_sat, :);
    fce_sat = fce_of_b(norm(b_sat)) / 1e6;                 % MHz at the spacecraft
    cos_th = b_sat(3) / norm(b_sat);                       % wave normal points down; B has a down component

    for variant = {'iri3d', 'homogeneous'}
        if strcmp(variant{1}, 'iri3d'), en = en_iri; else, en = en_hom; end
        first = true;
        for mode = [1 -1]
            if mode == 1, fr = f_o; mname = 'O'; else, fr = f_x; mname = 'X'; end
            nf = numel(fr);
            args = {lat0, lon0, sat_ht, -90 * ones(1, nf), zeros(1, nf), fr, mode, 1, tol};
            if first
                [~, ~, sv0] = raytrace_3d(args{:}, en, en, zero_nu, iono_grid_parms, Bx, By, Bz, geomag_grid_parms);
                first = false;
            else
                [~, ~, sv0] = raytrace_3d(args{:});
            end
            % the toolkit's own starting state for a downward ray at the spacecraft, with the wave normal's length
            % set to the refractive index of this mode there (see the header)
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
                h = rp(k).height; la = rp(k).lat; lo_ = rp(k).lon;
                [~, im] = min(h);
                [rng, az] = latlon2raz(la(im), lo_(im), lat0, lon0, 'wgs84');
                [rng_e, az_e] = latlon2raz(la(end), lo_(end), lat0, lon0, 'wgs84');
                % where the ray is when it climbs back through the spacecraft height: by reversibility it should be
                % where it started (a check of the integration, not an input)
                j = find(h(im:end) >= sat_ht, 1) + im - 1;
                if isempty(j) || j == im
                    rn = NaN; re = NaN;
                else
                    w = (sat_ht - h(j-1)) / (h(j) - h(j-1));
                    [rng_r, az_r] = latlon2raz(la(j-1) + w*(la(j)-la(j-1)), lo_(j-1) + w*(lo_(j)-lo_(j-1)), lat0, lon0, 'wgs84');
                    rn = rng_r * cosd(az_r); re = rng_r * sind(az_r);
                end
                rows{end+1} = [c, strcmp(variant{1}, 'homogeneous'), mode, fr(k), fr(k)/fof2, rd(k).ray_label(1), ...
                               h(im), la(im), lo_(im), rng * cosd(az), rng * sind(az), h(end), ...
                               rng_e * cosd(az_e), rng_e * sind(az_e), rd(k).group_range(1), max(h), rn, re]; %#ok<AGROW>
            end
        end
    end
    fprintf('case %s done, foF2 %.2f MHz, %.0f s\n', case_name, fof2, toc(t_start));
end

M = vertcat(rows{:});
P = vertcat(prof_rows{:});
files = struct();
files.profile = fullfile(out_dir, ['wp6p4_lateral_profile_' o.Tag '.csv']);
files.rays    = fullfile(out_dir, ['wp6p4_lateral_rays_' o.Tag '.csv']);
write_csv(files.profile, {'case', 'alt_km', 'ne_m3', 'bn_t', 'be_t', 'bd_t'}, P);
write_csv(files.rays, {'case', 'homogeneous', 'ox_mode', 'freq_mhz', 'freq_over_fof2', 'ray_label', 'refl_height_km', ...
                        'refl_lat_deg', 'refl_lon_deg', 'north_m', 'east_m', 'end_height_km', 'end_north_m', 'end_east_m', ...
                        'group_range_km', 'max_height_km', 'return_north_m', 'return_east_m'}, M);

[~, commit] = system(sprintf('git -C "%s" rev-parse HEAD', repo));
info = struct('files', files, 'elapsed_s', toc(t_start), 'commit', strtrim(commit));
try, info.pharlap_version = pharlap_version; catch, info.pharlap_version = 'unknown'; end
side = struct('producer', 'matlab', 'script', 'scripts/matlab/wp6_p4_lateral_raytrace.m', 'commit', info.commit, ...
              'cases', o.Cases, 'UT', o.UT, 'R12', o.R12, 'sat_alt_km', sat_ht, 'fractions', o.Fractions, ...
              'tol', tol, 'grid', struct('lat_inc_deg', lat_inc, 'n', n_ll, 'ht_km', [ht_start ht_inc num_ht]), ...
              'pharlap_version', info.pharlap_version, 'iri', 'iri2020 (PHaRLAP gen_iono_grid_3d), default options', ...
              'field', 'igrf2020', 'launch', 'elevation -90 deg (wave normal vertical, downward)', ...
              'reflection_point', 'lowest point of the ray path');
for f = {files.profile, files.rays}
    fid = fopen([f{1}(1:end-4) '.json'], 'w'); fwrite(fid, jsonencode(side, 'PrettyPrint', true)); fclose(fid);
end
fprintf('wrote %s\n      %s\n', files.profile, files.rays);
end

function mu = ah_index(x_sqrt, y, theta, mode)
% Appleton-Hartree refractive index without collisions: x_sqrt = f_N/f, y = f_H/f, theta from the field to the wave
% normal; mode 1 is the ordinary wave (upper sign), -1 the extraordinary (Budden 1961, eq. 6.1).
x = x_sqrt^2;
yt2 = (y*sin(theta))^2; yl2 = (y*cos(theta))^2;
root = sqrt(yt2^2/(4*(1-x)^2) + yl2);
m2 = 1 - x / (1 - yt2/(2*(1-x)) + mode*root);
if m2 <= 0, error('wp6_p4_lateral_raytrace:evanescent', 'the wave is evanescent at the spacecraft (mu^2 = %g)', m2); end
mu = sqrt(m2);
end

function write_csv(path, header, M)
fid = fopen(path, 'w');
fprintf(fid, '%s\n', strjoin(header, ','));
fclose(fid);
writematrix(M, path, 'WriteMode', 'append');
end
