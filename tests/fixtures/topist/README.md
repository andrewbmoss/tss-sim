# TOPIST fixture

`1976081T205850_ott_isis2_topist_avg_bin.asc` is one unmodified TOPIST output
file (ISIS-2, 21 March 1976, 20:58:50 UT, readout station OTT), 14 KB, from the
NASA Space Physics Data Facility, `topside_sounder/topist_ne_profile_ascii/OTT_45N_284E/isis2/1976/03/`.

TOPIST was written by B. W. Reinisch and colleagues at the University of
Massachusetts Lowell (Center for Atmospheric Research); the ISIS ionograms were
digitised under the NASA GSFC ISIS/Alouette Topside Sounder Data Restoration
Project (R. F. Benson).  The data are a US Government work in the public domain,
and the archive asks that SPDF, the TOPIST group and the GSFC digitisation be
acknowledged.  The format is described in `00readme.txt` of the same directory
(`tests/unit/test_spdf_topist.py` reads it).

The file is checked in so that the parser is tested without the network.
