function files = tss_b2_iri_profiles(out_dir)
%   Layer:        L0
%   WP:           WP2, WP10
%   Claims:       C3
%   Status:       implemented (input of the B2 check in tss.studies.oblique_b2)
%   Requirements: MIS-06
%
%   Writes the IRI-2020 electron density profiles that the B2 check of the Chartier et al. 2022 Fig. 2 geometry reads:
%   iri_sat1.csv (26 N 80 W), iri_mid.csv (26 N 75 W) and iri_sat2.csv (26 N 70 W), header alt_km,ne_m3, 100 to 1000 km
%   every 5 km, electron density in m^-3.
%
%   THE CALL
%     gen_iono_grid_3d(UT, R12, iono_grid_parms, geomag_grid_parms, 0)   (PHaRLAP 4.7.4, IRI-2020, IGRF-2020)
%     UT = [2019 9 21 0 0], R12 = 100, one 1 x 1 latitude-longitude grid per site (no interpolation of a coarse grid),
%     iono_grid_parms = [26 1 1 lon 1 1 100 5 181], geomag_grid_parms = [26 2 2 lon 2 2 100 10 91].
%     Density = plasma frequency (MHz)^2 / 80.6164e-6 cm^-3, times 1e6.
%
%   NEEDS
%     PHaRLAP on the MATLAB path (run startup_tss first, which finds it).  Starts the parallel pool that gen_iono_grid_3d uses.
%
%   Inputs
%     out_dir   folder to write to; default <repo>/results/b2_iri_profiles.  The pinned copy is
%               data/reference/oblique_b2_iri_profiles and is not written by default.
%
%   Outputs
%     files     cellstr of the three files written
%
%   Example
%     startup_tss;  tss_b2_iri_profiles;
%     matlab -batch "startup_tss; tss_b2_iri_profiles('results/b2_iri_profiles')"
    if nargin < 1 || isempty(out_dir)
        here = fileparts(mfilename('fullpath'));              % <repo>/matlab/tss
        out_dir = fullfile(here, '..', '..', 'results', 'b2_iri_profiles');
    end
    if ~isfolder(out_dir); mkdir(out_dir); end
    assert(exist('gen_iono_grid_3d', 'file') == 2, 'tss_b2_iri_profiles:pharlap', ...
        'gen_iono_grid_3d is not on the path; run startup_tss first');

    UT = [2019 9 21 0 0];
    R12 = 100;
    hts = 100:5:1000;
    pts = {'iri_sat1.csv', 26, -80; 'iri_mid.csv', 26, -75; 'iri_sat2.csv', 26, -70};
    files = cell(size(pts, 1), 1);
    for k = 1:size(pts, 1)
        lat = pts{k, 2};
        lon = pts{k, 3};
        iono_grid_parms = [lat, 1, 1, lon, 1, 1, hts(1), 5, numel(hts)];
        geomag_grid_parms = [lat, 2, 2, lon, 2, 2, hts(1), 10, ceil(numel(hts) * 5 / 10)];
        pf = gen_iono_grid_3d(UT, R12, iono_grid_parms, geomag_grid_parms, 0);
        pf = squeeze(pf);
        pf = pf(:);
        assert(numel(pf) == numel(hts), 'tss_b2_iri_profiles:size', 'unexpected grid size');
        ne_m3 = pf.^2 / 80.6164e-6 * 1e6;
        [nm, i] = max(ne_m3);
        fprintf('%s lat %g lon %g: foF2 = %.4f MHz, hmF2 = %g km, NmF2 = %.4e m^-3\n', ...
            pts{k, 1}, lat, lon, sqrt(80.6 * nm) / 1e6, hts(i), nm);
        T = table(hts(:), ne_m3, 'VariableNames', {'alt_km', 'ne_m3'});
        files{k} = fullfile(out_dir, pts{k, 1});
        writetable(T, files{k});
    end
end
