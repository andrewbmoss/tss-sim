function info = wp2_p1_iri3d_followup(out_dir, varargin)
%   Layer:        L1
%   WP:           WP2
%   Claims:       C2
%   Status:       exploratory
%   Requirements: SCI-07, SCI-09
%
%   WP2 P1 follow-up to WP6 P4: why the analytic lateral offset of a vertical sounding and PHaRLAP's disagree
%   on the 3-D IRI grid (0 of 6 case-and-mode rows within 10 %) and not on a horizontally uniform ionosphere
%   (6 of 6).  The set-up is that of wp6_p4_lateral_raytrace.m (same grids, frequencies, launch and starting
%   wave normal), traced under these variants:
%
%     iri_tol       the 3-D IRI grid at the toolkit's tolerance (reproduces the pinned run)
%     hom_tol       the profile at the origin repeated at every node, the same tolerance
%     iri_tight     the 3-D IRI grid at tol = 1e-10, steps 0.001 to 1 km
%     hom_tight     the uniform grid at that tolerance
%     iri_fine      the 3-D IRI grid at half the horizontal node spacing (0.125 deg), the toolkit tolerance
%     replay        the uniform profile times exp(G_lat(h) y + G_lon(h) x), where G is IRI's logarithmic
%                   gradient of electron density up the column at the origin (central difference over one
%                   node each way).  This keeps the gradient at the origin and drops every higher term of the grid.
%     replay_half   the same with the gradient times 0.5, to test linearity
%     replay_double the same with the gradient times 2
%     nofield_iri   no magnetic field (OX_mode 0) through the IRI grid, at the O frequencies
%     nofield_hom   the same through the uniform grid
%
%   Inputs
%     out_dir        directory for the CSV files (created if absent)
%     'Cases'        N-by-2 [lat_deg lon_deg].  Default [15 0; 45 0; 70 0]
%     'Variants'     cell array of the names above.  Default all
%     'Fractions'    as wp6_p4_lateral_raytrace.m.  Default [0.15 0.4 0.65 0.9]
%     'UT', 'R12', 'SatAltKm', 'Tag'    as there
%
%   Files (out_dir/wp2p1_iri3d_<what>_<tag>.csv)
%     rays       one row per case, variant, mode and frequency
%     gradient   per case and height: the origin profile and IRI's logarithmic gradients, per km
%
%   Run from MATLAB:  wp2_p1_iri3d_followup(tss_repo_root('data','bridge','matlab'))

p = inputParser;
addParameter(p, 'Cases', [15 0; 45 0; 70 0]);
addParameter(p, 'UT', [2026 3 21 12 0]);
addParameter(p, 'R12', 105);
addParameter(p, 'SatAltKm', 500);
addParameter(p, 'Fractions', [0.15 0.4 0.65 0.9]);
addParameter(p, 'Variants', {'iri_tol', 'hom_tol', 'iri_tight', 'hom_tight', 'iri_fine', 'replay', 'replay_half', 'replay_double', 'nofield_iri', 'nofield_hom'});
addParameter(p, 'Tag', 'iri2020_r12-105');
parse(p, varargin{:});
o = p.Results;

if ~isfolder(out_dir), mkdir(out_dir); end
t_start = tic;
here = fileparts(mfilename('fullpath'));
repo = fileparts(fileparts(here));
addpath(fullfile(repo, 'matlab')); startup_tss;

pfsq_to_ne = 1 / 80.6163849431291e-12;
Q_E = 1.602176634e-19; M_E = 9.1093837015e-31;
fce_of_b = @(b) Q_E * b / (2 * pi * M_E);
KM_PER_DEG = 111.2;

ht_start = 80; ht_inc = 2; num_ht = 261;
heights = ht_start + ht_inc * (0:num_ht-1);
sat_ht = o.SatAltKm;
tol_std = [1e-8 0.01 5];
tol_tight = [1e-10 0.001 1.0];

out = struct('case_idx', {}, 'lat_deg', {}, 'variant', {}, 'ox_mode', {}, 'freq_mhz', {}, 'freq_over_fof2', {}, ...
             'ray_label', {}, 'refl_height_km', {}, 'north_m', {}, 'east_m', {}, 'end_height_km', {}, ...
             'return_north_m', {}, 'return_east_m', {}, 'group_range_km', {}, 'max_height_km', {}, 'tol1', {});
grad_rows = {};
for c = 1:size(o.Cases, 1)
    lat0 = o.Cases(c, 1); lon0 = o.Cases(c, 2);
    n_ll = 13; ic = 7;
    G0 = build_grids(o.UT, o.R12, lat0, lon0, 0.25, n_ll, ht_start, ht_inc, num_ht);
    zero_nu = zeros(size(G0.pf));
    en_iri = G0.pf.^2 / 80.6164e-6;

    pf0 = squeeze(G0.pf(ic, ic, :));
    ne0 = pf0.^2 * pfsq_to_ne;
    bned = zeros(num_ht, 3);
    for k = 1:num_ht
        b = igrf2020(lat0, lon0, o.UT, heights(k));
        bned(k, :) = b(1:3);
    end
    fof2 = max(pf0);
    en_hom = repmat(reshape(pf0.^2 / 80.6164e-6, 1, 1, num_ht), n_ll, n_ll, 1);

    % IRI's logarithmic gradient of electron density up the origin column, per km
    y_km = ((1:n_ll) - ic) * 0.25 * KM_PER_DEG;
    x_km = ((1:n_ll) - ic) * 0.25 * KM_PER_DEG;      % lon_inc = 0.25/cos(lat), so 0.25 deg of great circle
    lnne = 2 * log(max(G0.pf, 1e-6));
    Glat = squeeze(lnne(ic+1, ic, :) - lnne(ic-1, ic, :)) / (y_km(ic+1) - y_km(ic-1));
    Glon = squeeze(lnne(ic, ic+1, :) - lnne(ic, ic-1, :)) / (x_km(ic+1) - x_km(ic-1));
    grad_rows{end+1} = [repmat(c, num_ht, 1), repmat(lat0, num_ht, 1), heights(:), ne0(:), Glat(:), Glon(:)]; %#ok<AGROW>
    rep_shape = reshape(Glat, 1, 1, num_ht) .* reshape(y_km, n_ll, 1) + reshape(Glon, 1, 1, num_ht) .* reshape(x_km, 1, n_ll);

    [~, ih] = max(pf0);
    fce_ref = fce_of_b(norm(bned(ih, :))) / 1e6;
    i_sat = round((sat_ht - ht_start) / ht_inc) + 1;
    pf_sat = pf0(i_sat);
    f_p = pf_sat + o.Fractions * (0.97 * fof2 - pf_sat);
    fr_set = struct('o', f_p, 'x', fce_ref/2 + sqrt((fce_ref/2)^2 + f_p.^2));
    b_sat = bned(i_sat, :);
    fce_sat = fce_of_b(norm(b_sat)) / 1e6;
    cos_th = b_sat(3) / norm(b_sat);

    G_fine = [];
    for v = 1:numel(o.Variants)
        vn = o.Variants{v};
        tv = tic;
        G = G0; en = en_iri; tol = tol_std; modes = [1 -1]; nu = zero_nu;
        switch vn
            case 'iri_tol'
            case 'hom_tol',   en = en_hom;
            case 'iri_tight', tol = tol_tight;
            case 'hom_tight', en = en_hom; tol = tol_tight;
            case 'iri_fine'
                if isempty(G_fine)
                    G_fine = build_grids(o.UT, o.R12, lat0, lon0, 0.125, 2*(n_ll-1)+1, ht_start, ht_inc, num_ht);
                end
                G = G_fine; en = G_fine.pf.^2 / 80.6164e-6; nu = zeros(size(G_fine.pf));
            case 'replay',        en = en_hom .* exp(1.0 * rep_shape);
            case 'replay_half',   en = en_hom .* exp(0.5 * rep_shape);
            case 'replay_double', en = en_hom .* exp(2.0 * rep_shape);
            case 'nofield_iri', modes = 0;
            case 'nofield_hom', modes = 0; en = en_hom;
            otherwise, error('wp2_p1_iri3d_followup:variant', 'unknown variant %s', vn);
        end
        R = trace_variant(lat0, lon0, sat_ht, fr_set, modes, tol, G, en, nu, pf_sat, fce_sat, cos_th);
        for q = 1:numel(R)
            r = R(q);
            out(end+1) = struct('case_idx', c, 'lat_deg', lat0, 'variant', vn, 'ox_mode', r.mode, 'freq_mhz', r.f, ...
                'freq_over_fof2', r.f / fof2, 'ray_label', r.label, 'refl_height_km', r.h, 'north_m', r.n, 'east_m', r.e, ...
                'end_height_km', r.end_h, 'return_north_m', r.rn, 'return_east_m', r.re, 'group_range_km', r.gr, ...
                'max_height_km', r.maxh, 'tol1', tol(1)); %#ok<AGROW>
        end
        fprintf('case %d (%g N) variant %-14s done, %.0f s (total %.0f s)\n', c, lat0, vn, toc(tv), toc(t_start));
    end
end

files = struct();
files.rays = fullfile(out_dir, ['wp2p1_iri3d_rays_' o.Tag '.csv']);
files.gradient = fullfile(out_dir, ['wp2p1_iri3d_gradient_' o.Tag '.csv']);
writetable(struct2table(out), files.rays);
GR = vertcat(grad_rows{:});
fid = fopen(files.gradient, 'w'); fprintf(fid, 'case,lat_deg,alt_km,ne_m3,glat_per_km,glon_per_km\n'); fclose(fid);
writematrix(GR, files.gradient, 'WriteMode', 'append');

[~, commit] = system(sprintf('git -C "%s" rev-parse HEAD', repo));
info = struct('files', files, 'elapsed_s', toc(t_start), 'commit', strtrim(commit));
side = struct('producer', 'matlab', 'script', 'scripts/matlab/wp2_p1_iri3d_followup.m', 'commit', info.commit, ...
              'cases', o.Cases, 'UT', o.UT, 'R12', o.R12, 'sat_alt_km', sat_ht, 'fractions', o.Fractions, ...
              'variants', {o.Variants}, 'tol_std', tol_std, 'tol_tight', tol_tight, 'elapsed_s', info.elapsed_s);
fid = fopen([files.rays(1:end-4) '.json'], 'w'); fwrite(fid, jsonencode(side, 'PrettyPrint', true)); fclose(fid);
fprintf('wrote %s\n      %s\n', files.rays, files.gradient);
end

function G = build_grids(UT, R12, lat0, lon0, lat_inc, n_ll, ht_start, ht_inc, num_ht)
half = (n_ll - 1) / 2;
lon_inc = lat_inc / cosd(lat0);
G.ig = [lat0 - half*lat_inc, lat_inc, n_ll, lon0 - half*lon_inc, lon_inc, n_ll, ht_start, ht_inc, num_ht];
B_lat_inc = 0.5; B_lon_inc = 0.5 / cosd(lat0); B_ht_inc = 20;
G.gg = [lat0 - half*lat_inc, B_lat_inc, ceil((n_ll-1)*lat_inc/B_lat_inc)+1, ...
        lon0 - half*lon_inc, B_lon_inc, ceil((n_ll-1)*lon_inc/B_lon_inc)+1, ...
        ht_start, B_ht_inc, ceil((num_ht-1)*ht_inc/B_ht_inc)+1];
[G.pf, ~, ~, G.Bx, G.By, G.Bz] = gen_iono_grid_3d(UT, R12, G.ig, G.gg, 0);
end

function R = trace_variant(lat0, lon0, sat_ht, fr_set, modes, tol, G, en, zero_nu, pf_sat, fce_sat, cos_th)
R = struct('mode', {}, 'f', {}, 'label', {}, 'h', {}, 'n', {}, 'e', {}, 'end_h', {}, 'rn', {}, 're', {}, 'gr', {}, 'maxh', {});
first = true;
for mode = modes
    if mode == -1, fr = fr_set.x; else, fr = fr_set.o; end
    nf = numel(fr);
    args = {lat0, lon0, sat_ht, -90 * ones(1, nf), zeros(1, nf), fr, mode, 1, tol};
    if first
        [~, ~, sv0] = raytrace_3d(args{:}, en, en, zero_nu, G.ig, G.Bx, G.By, G.Bz, G.gg);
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
        h = rp(k).height; la = rp(k).lat; lo_ = rp(k).lon;
        [~, im] = min(h);
        [rng, az] = latlon2raz(la(im), lo_(im), lat0, lon0, 'wgs84');
        j = find(h(im:end) >= sat_ht, 1) + im - 1;
        if isempty(j) || j == im
            rn = NaN; re = NaN;
        else
            w = (sat_ht - h(j-1)) / (h(j) - h(j-1));
            [rng_r, az_r] = latlon2raz(la(j-1) + w*(la(j)-la(j-1)), lo_(j-1) + w*(lo_(j)-lo_(j-1)), lat0, lon0, 'wgs84');
            rn = rng_r * cosd(az_r); re = rng_r * sind(az_r);
        end
        R(end+1) = struct('mode', mode, 'f', fr(k), 'label', rd(k).ray_label(1), 'h', h(im), 'n', rng * cosd(az), ...
                          'e', rng * sind(az), 'end_h', h(end), 'rn', rn, 're', re, 'gr', rd(k).group_range(1), 'maxh', max(h)); %#ok<AGROW>
    end
end
end

function mu = ah_index(x_sqrt, y, theta, mode)
x = x_sqrt^2;
if mode == 0
    mu = sqrt(1 - x);
    return
end
yt2 = (y*sin(theta))^2; yl2 = (y*cos(theta))^2;
root = sqrt(yt2^2/(4*(1-x)^2) + yl2);
m2 = 1 - x / (1 - yt2/(2*(1-x)) + mode*root);
if m2 <= 0, error('wp2_p1_iri3d_followup:evanescent', 'the wave is evanescent at the spacecraft (mu^2 = %g)', m2); end
mu = sqrt(m2);
end
