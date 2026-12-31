function info = tss_link_profiles(cases_csv, out_mat, ht_start, ht_step, num_ht)
%   Layer:        L0
%   WP:           WP2, WP7
%   Claims:       C2
%   Status:       implemented
%   Requirements: SCI-01
%
%   IRI-2020 profiles through PHaRLAP with a PER-CASE set of overrides, for the study topside_bottomside_link.
%   tss_iri_profiles applies one option set to every point; the link study needs a different foF2, hmF2, B0, B1,
%   bottomside model or topside model for each profile (the truth, the reference and the updated profile of one case).
%
%   WHAT IT READS   cases_csv, a header row then one row per profile, all numeric:
%     id, year, month, day, hour_utc, minute_utc, lat_deg, lon_deg, r12, fof2_mhz, hmf2_km, b0_km, b1, b0b1_model,
%     topside_model, f1_model
%   r12 is the yearly smoothed sunspot number, or -1 for the epoch's own indices.  An overridden quantity is NaN to leave it
%   to IRI.  b0b1_model 0 ABT-2009 (IRI's default), 1 Bil-2000, 2 Gul-1987.  topside_model 0 NeQuick (default), 1 IRI-2001,
%   2 IRI-2001 corrected.  f1_model 0 Scotto-1997 no L (default), 1 none.  b1 is ignored unless b0_km is given.
%
%   WHAT IT WRITES  out_mat: id, ne_m3 (n by num_ht), alt_km, extra (n by 6: NmF2 m^-3, hmF2 km, B0 km, B1, foF2 MHz taken
%   from NmF2, failed flag).  Every other IRI option is set to the explicit value of tss_iri_profiles, and the foF2 and hmF2
%   storm models are off, so a profile depends on nothing that is not on its row.  A point that raises an error is an all-NaN
%   row with failed = 1.
%
%   Run:  matlab -batch "addpath('matlab'); startup_tss; tss_link_profiles('<cases.csv>', '<out.mat>', 80, 1, 621)"

narginchk(2, 5);
if nargin < 3, ht_start = 80; end
if nargin < 4, ht_step = 1; end
if nargin < 5, num_ht = 621; end
t0 = tic;
root = getenv('TSS_PHARLAP_PATH');
if isempty(root), root = getenv('PHARLAP_ROOT'); end
if isempty(root) || ~isfolder(fullfile(root, 'mex'))
    root = 'C:\Users\Andrew\PhD\Chartier Verification\pharlap_4.7.4';
end
addpath(fullfile(root, 'src', 'matlab'), fullfile(root, 'dat'));
addpath(fullfile(root, 'mex'));
setenv('DIR_MODELS_REF_DAT', fullfile(root, 'dat'));

C = readmatrix(cases_csv, 'NumHeaderLines', 1);
n = size(C, 1);
alt = ht_start + ht_step * (0:num_ht-1);
ne = nan(n, num_ht);
extra = nan(n, 6);
b0b1 = {'ABT-2009', 'Bil-2000', 'Gul-1987'};
tops = {'NeQuick', 'IRI-2001', 'IRI-2001 corrected'};
for k = 1:n
    o = struct();
    o.iri_messages = 'off';
    o.foF2_coeffs = 'URSI';
    o.hmF2_model = 'Shubin-COSMIC';
    o.Ne_tops_limited = 'f10.7 limited';
    o.Ne_profile_calc = 'standard';
    o.Ni_model = 'RBV-2010 & TTS-2005';
    o.Te_topside_model = 'TBT-2012';
    o.D_model = 'IRI-1990';
    o.plasmasphere = 'Ozhogin';
    o.plasmapause = 'without';
    o.foF2_storm = 'off';
    o.hmF2_storm = 'off';
    o.Ne_B0B1_model = b0b1{C(k, 14) + 1};
    o.Ne_topside_model = tops{C(k, 15) + 1};
    if C(k, 16) == 1, o.F1_model = 'none'; end
    if isfinite(C(k, 10)), o.foF2 = C(k, 10); end
    if isfinite(C(k, 11)), o.hmF2 = C(k, 11); end
    if isfinite(C(k, 12)), o.B0 = C(k, 12); if isfinite(C(k, 13)), o.B1 = C(k, 13); end, end
    UT = [C(k, 2), C(k, 3), C(k, 4), C(k, 5), C(k, 6)];
    try
        [iono, e] = iri2020(C(k, 7), C(k, 8), C(k, 9), UT, ht_start, ht_step, num_ht, o);
        row = iono(1, 1:num_ht); row(row < 0) = NaN;
        ne(k, :) = row;
        extra(k, :) = [e(1), e(2), e(10), e(35), sqrt(e(1) * 80.6) / 1e6, 0];
    catch ME
        extra(k, 6) = 1;
        if sum(extra(:, 6) == 1) <= 5, fprintf(2, 'case %d failed: %s\n', C(k, 1), ME.message); end
    end
    if mod(k, 2000) == 0, fprintf('  %d / %d  %.0f s\n', k, n, toc(t0)); end
end
id = C(:, 1);
ne_m3 = ne; alt_km = alt;
save(out_mat, 'id', 'ne_m3', 'alt_km', 'extra', '-v7');
info = struct('n', n, 'n_failed', sum(extra(:, 6) == 1), 'elapsed_s', toc(t0), 'out', out_mat);
disp(info);
end
