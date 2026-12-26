function info = tss_zawdie_profiles(request_json, out_dir)
%   Layer:        L0
%   WP:           WP8
%   Claims:       C1
%   Status:       implemented
%   Requirements: INS-10
%
%   The IRI and NRLMSISE-00 profiles behind the V3 replication of Zawdie et al. (2017, Radio Science 52,
%   767-783, Fig. 1): the electron density, the temperatures and the neutral composition at one place and
%   time, on a uniform height grid, for the collision frequency of the absorption study
%   (tss.studies.zawdie_absorption).  Nothing here computes an absorption.
%
%   WHAT IT READS
%   The Python study writes one JSON file, for example data/bridge/python/zawdie_request_<tag>.json:
%     tag           the eight-character name that the output files carry
%     points        a list of {name, year, month, day, hour_ut, minute_ut, lat_deg, lon_deg}
%     alt_km        {start, step, count} of the uniform grid, start at least 65 km (IRI's lower limit)
%     r12           -1 reads R12 and IG12 from the index file by date (the default of the study)
%     iri_options   an optional struct of IRI option overrides
%   Nothing is assumed beyond that: the options of IRI are set here in one place and recorded in the sidecar.
%
%   WHAT IT DOES
%   For each point it calls iri2020 (PHaRLAP) for the electron density (row 1), the neutral temperature (row 2),
%   the ion temperature (row 3) and the electron temperature (row 4), all on the same grid, and nrlmsise00
%   (PHaRLAP) for the number densities of N2, O2, O, He and H in cm^-3 and the neutral temperature.  IRI's -1
%   sentinel is written as NaN.  MSIS returns the species in the order He, O, N2, O2, Ar, mass, H, N, anomalous O.
%
%   WHAT IT WRITES  (to out_dir)
%     zawdie_profile_<tag>_<name>.csv
%         alt_km, ne_m3, tn_iri_k, ti_k, te_k, n_n2_cm3, n_o2_cm3, n_o_cm3, n_he_cm3, n_h_cm3, tn_msis_k
%     zawdie_profile_<tag>.json   sidecar: the request, the IRI options, the PHaRLAP root, the MSIS exospheric
%                                 and local temperatures at 120 km and at 300 km, the commit
%   MSIS is evaluated at every grid height.  The solar and geomagnetic indices of both models are the ones the
%   toolkits take from their own files for the date.
%
%   Usage (from the repository root):
%     matlab -batch "addpath('matlab'); startup_tss; tss_zawdie_profiles('<request.json>', '<out_dir>')"

req = jsondecode(fileread(request_json));
tag = char(req.tag);
if ~isfolder(out_dir)
    [ok, msg] = mkdir(out_dir);
    if ~ok, error('tss_zawdie_profiles:mkdir', 'could not create %s: %s', out_dir, msg); end
end

alt = req.alt_km.start + req.alt_km.step * (0:req.alt_km.count-1);
na  = numel(alt);
if alt(1) < 65 || alt(end) > 2000
    error('tss_zawdie_profiles:range', 'IRI has no profile below 65 km or above 2000 km, grid is %.0f-%.0f km', alt(1), alt(end));
end

R12 = req.r12;
iri_options = struct('iri_messages', 'off', 'Ne_topside_model', 'NeQuick', 'foF2_coeffs', 'URSI', ...
    'Ne_B0B1_model', 'ABT-2009', 'hmF2_model', 'Shubin-COSMIC', 'Ne_tops_limited', 'f10.7 limited', ...
    'Ne_profile_calc', 'standard', 'Ni_model', 'RBV-2010 & TTS-2005', 'Te_topside_model', 'TBT-2012', ...
    'D_model', 'IRI-1990', 'plasmasphere', 'Ozhogin', 'plasmapause', 'without');
if isfield(req, 'iri_options') && isstruct(req.iri_options)
    f = fieldnames(req.iri_options);
    for k = 1:numel(f), iri_options.(f{k}) = req.iri_options.(f{k}); end
end

t0 = tic;
files = {};
pts = req.points;
if isstruct(pts) && numel(pts) == 1, pts = {pts}; end
msis_note = struct();
for k = 1:numel(pts)
    if iscell(pts), p = pts{k}; else, p = pts(k); end
    UT = [p.year p.month p.day p.hour_ut p.minute_ut];
    [iono, iono_extra] = iri2020(p.lat_deg, p.lon_deg, R12, UT, alt(1), req.alt_km.step, na, iri_options); %#ok<ASGLU>
    ne = iono(1, 1:na);  tn = iono(2, 1:na);  ti = iono(3, 1:na);  te = iono(4, 1:na);
    ne(ne < 0) = NaN;  tn(tn < 0) = NaN;  ti(ti < 0) = NaN;  te(te < 0) = NaN;

    [d, t] = nrlmsise00(p.lat_deg*ones(size(alt)), p.lon_deg*ones(size(alt)), alt, UT);
    he = d(1, :);  o = d(2, :);  n2 = d(3, :);  o2 = d(4, :);  h = d(7, :);
    if size(t, 1) >= 2, tn_msis = t(2, :); else, tn_msis = nan(1, na); end

    out = fullfile(out_dir, sprintf('zawdie_profile_%s_%s.csv', tag, char(p.name)));
    fid = fopen(out, 'w');
    if fid < 0, error('tss_zawdie_profiles:write', 'could not open %s', out); end
    fprintf(fid, 'alt_km,ne_m3,tn_iri_k,ti_k,te_k,n_n2_cm3,n_o2_cm3,n_o_cm3,n_he_cm3,n_h_cm3,tn_msis_k\n');
    block = [alt(:), ne(:), tn(:), ti(:), te(:), n2(:), o2(:), o(:), he(:), h(:), tn_msis(:)];
    fprintf(fid, '%.10g,%.6e,%.6g,%.6g,%.6g,%.6e,%.6e,%.6e,%.6e,%.6e,%.6g\n', block.');
    fclose(fid);
    files{end+1} = out; %#ok<AGROW>
    i120 = find(alt >= 120, 1);  i300 = find(alt >= 300, 1);
    msis_note.(char(p.name)) = struct('exospheric_temperature_k', t(1, 1), ...
        'local_temperature_120km_k', tn_msis(i120), 'local_temperature_300km_k', tn_msis(i300));
end

side = struct();
side.producer     = 'matlab';
side.generator    = 'tss_zawdie_profiles';
side.tss_version  = tss_version();
side.created_utc  = char(datetime('now', 'TimeZone', 'UTC', 'Format', 'uuuu-MM-dd''T''HH:mm:ss'));
side.request      = req;
side.iri_options  = iri_options;
side.r12          = R12;
side.msis         = msis_note;
side.files        = files;
side.elapsed_s    = toc(t0);
side.note = ['IRI-2020 through PHaRLAP (the paper used IRI-2016) and NRLMSISE-00.  IRI -1 is written as NaN.  The solar and ' ...
             'geomagnetic indices are the toolkits own for the date.'];
fid = fopen(fullfile(out_dir, sprintf('zawdie_profile_%s.json', tag)), 'w');
fwrite(fid, jsonencode(side, 'PrettyPrint', true));
fclose(fid);

info = struct('files', {files}, 'elapsed_s', side.elapsed_s, 'tag', tag);
fprintf('tss_zawdie_profiles: %d points x %d heights in %.1f s\n', numel(pts), na, side.elapsed_s);
end
