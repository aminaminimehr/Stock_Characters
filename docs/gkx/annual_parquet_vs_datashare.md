# annual.parquet (rebuilt) vs datashare

- Datashare: `Supplementary_assistive_files\datashare.csv`
- Before: `dl_blt_Characters\outputs\panel\final_panel_dl_blt.csv`
- After: `dl_blt_Characters\outputs\characters\annual.parquet`

Spearman uses `signal_yyyymm` alignment; exact match is indicative (annual.parquet is not winsorized).

| datashare       | before_panel                      | after_panel              |   med_rho_before |   med_rho_after |   mean_rho_before |   mean_rho_after |   exact_before |   exact_after |
|:----------------|:----------------------------------|:-------------------------|-----------------:|----------------:|------------------:|-----------------:|---------------:|--------------:|
| absacc          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.999  |          0.999  |            0.9986 |           0.9986 |         0.9858 |        0.9858 |
| acc             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9992 |          0.9992 |            0.9986 |           0.9986 |         0.9761 |        0.976  |
| age             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9807 |          0.9807 |            0.9598 |           0.9598 |         0.8108 |        0.8057 |
| agr             | final_panel_dl_blt                | annual.parquet (rebuilt) |          -0.9977 |         -0.9977 |           -0.9973 |          -0.9973 |         0.0004 |        0.0004 |
| bm              | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9709 |          0.9714 |            0.9688 |           0.9697 |         0.6835 |        0.6828 |
| bm_ia           | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.935  |          0.9357 |            0.9151 |           0.914  |         0.0027 |        0.0029 |
| cashdebt        | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9981 |          0.9981 |            0.9921 |           0.9921 |         0.9789 |        0.9791 |
| cashpr          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9996 |           0.9996 |         0.9782 |        0.9785 |
| cfp             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9988 |          0.9988 |            0.9913 |           0.9913 |         0.9766 |        0.9791 |
| cfp_ia          | cfp_ia (SAS lag bug variant)      | annual.parquet (rebuilt) |           0.9129 |          0.8973 |            0.8463 |           0.7148 |         0.0333 |        0.0314 |
| cfp_ia          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.8938 |          0.8973 |            0.7145 |           0.7148 |         0.0287 |        0.0314 |
| chatoia         | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9822 |          0.9831 |            0.9817 |           0.9825 |         0.0549 |        0.0582 |
| chcsho          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.998  |          0.9981 |            0.9977 |           0.9977 |         0.9771 |        0.9771 |
| chempia         | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9703 |          0.9715 |            0.9558 |           0.9577 |         0.0497 |        0.0532 |
| chinv           | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.998  |          0.998  |            0.9976 |           0.9976 |         0.9772 |        0.9771 |
| chpmia          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9262 |          0.9325 |            0.9047 |           0.9084 |         0.0683 |        0.0723 |
| convind         | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9996 |           0.9996 |         0.9999 |        0.9999 |
| currat          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9996 |           0.9996 |         0.9787 |        0.979  |
| depr            | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9885 |        0.9886 |
| divi            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9966 |          0.9966 |            0.996  |           0.996  |         0.9997 |        0.9997 |
| divo            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9956 |          0.9956 |            0.9942 |           0.9943 |         0.9996 |        0.9996 |
| dy              | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9898 |        0.9895 |
| egr             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9973 |          0.9973 |            0.9966 |           0.9966 |         0.9763 |        0.9764 |
| ep              | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9995 |           0.9995 |         0.9791 |        0.9789 |
| gma             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9996 |          0.9996 |            0.9994 |           0.9994 |         0.9755 |        0.9755 |
| grcapx          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9906 |          0.982  |            0.9904 |           0.9741 |         0.9749 |        0.9616 |
| grltnoa         | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9975 |          0.9975 |            0.9968 |           0.9968 |         0.976  |        0.9759 |
| herf            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9791 |          0.983  |            0.9693 |           0.9712 |         0.092  |        0.0973 |
| hire            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9977 |          0.9977 |            0.9973 |           0.9973 |         0.9768 |        0.9769 |
| invest          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9967 |          0.9967 |            0.9965 |           0.9965 |         0.9756 |        0.9758 |
| lev             | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9886 |        0.9887 |
| lgr             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9974 |          0.9974 |            0.9969 |           0.9969 |         0.9762 |        0.9764 |
| mve_ia          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9778 |          0.9794 |            0.9753 |           0.9772 |         0.0317 |        0.0351 |
| operprof        | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9575 |          0.9575 |            0.9435 |           0.9435 |         0.6795 |        0.68   |
| orgcap          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9984 |          0.9985 |            0.9945 |           0.9946 |         0.7912 |        0.7915 |
| pchcapx_ia      | pchcapx_ia (SAS capx-lag variant) | annual.parquet (rebuilt) |           0.8998 |          0.8192 |            0.8843 |           0.7848 |         0.0391 |        0.0327 |
| pchcapx_ia      | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.8354 |          0.8192 |            0.7924 |           0.7848 |         0.0294 |        0.0327 |
| pchcurrat       | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9972 |          0.9972 |            0.9966 |           0.9966 |         0.977  |        0.9776 |
| pchdepr         | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9971 |          0.9971 |            0.997  |           0.997  |         0.9762 |        0.976  |
| pchgm_pchsale   | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9974 |          0.9974 |            0.997  |           0.997  |         0.9753 |        0.9755 |
| pchquick        | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9972 |          0.9972 |            0.9967 |           0.9967 |         0.9759 |        0.976  |
| pchsale_pchinvt | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9979 |          0.9979 |            0.9973 |           0.9973 |         0.9761 |        0.9765 |
| pchsale_pchrect | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9969 |          0.9969 |            0.9968 |           0.9968 |         0.9754 |        0.9758 |
| pchsale_pchxsga | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9979 |          0.9979 |            0.9975 |           0.9975 |         0.9755 |        0.9758 |
| pchsaleinv      | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9978 |          0.9978 |            0.9972 |           0.9972 |         0.9862 |        0.9863 |
| pctacc          | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9994 |          0.9994 |            0.9987 |           0.9987 |         0.9778 |        0.9783 |
| ps              | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9788 |          0.9787 |            0.9814 |           0.9814 |         0.1045 |        0.1045 |
| quick           | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9996 |           0.9996 |         0.9787 |        0.979  |
| rd              | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9889 |          0.9889 |            0.9741 |           0.9742 |         0.9923 |        0.9923 |
| rd_mve          | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9999 |           0.9999 |         0.9892 |        0.9893 |
| rd_sale         | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9999 |           0.9999 |         0.989  |        0.9893 |
| realestate      | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9995 |           0.9995 |         0.9886 |        0.9886 |
| roic            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9997 |           0.9997 |         0.9775 |        0.9774 |
| salecash        | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9885 |        0.9886 |
| saleinv         | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9886 |        0.9888 |
| salerec         | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9996 |           0.9996 |         0.9881 |        0.9883 |
| secured         | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9994 |           0.9994 |         0.9888 |        0.9888 |
| securedind      | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9996 |          0.9996 |            0.9973 |           0.9973 |         0.9997 |        0.9997 |
| sgr             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.998  |          0.998  |            0.9977 |           0.9977 |         0.976  |        0.9762 |
| sin             | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9873 |          0.9873 |            0.9851 |           0.9851 |         0.9997 |        0.9997 |
| sp              | final_panel_dl_blt                | annual.parquet (rebuilt) |           1      |          1      |            0.9998 |           0.9998 |         0.9886 |        0.9887 |
| tang            | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9999 |          0.9999 |            0.9997 |           0.9997 |         0.9891 |        0.9882 |
| tb              | final_panel_dl_blt                | annual.parquet (rebuilt) |           0.9832 |          0.9845 |            0.9717 |           0.9735 |         0.0385 |        0.0423 |

## Availability by period (selected)

### bm

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2257 |      2331 |      2184 |        73 |        147 |
| 1980-89  |     4557 |      4657 |      4328 |       229 |        329 |
| 1990-99  |     6251 |      6359 |      5889 |       363 |        470 |
| 2000-09  |     5748 |      5979 |      5480 |       268 |        500 |
| 2010-18  |     4600 |      4627 |      4360 |       240 |        266 |
| 2019-21  |     4048 |      4483 |      3783 |       264 |        700 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2257 |      2295 |      2197 |        60 |         98 |
| 1980-89  |     4557 |      4467 |      4409 |       147 |         58 |
| 1990-99  |     6251 |      6143 |      6074 |       177 |         68 |
| 2000-09  |     5748 |      5690 |      5647 |       101 |         43 |
| 2010-18  |     4600 |      4555 |      4525 |        75 |         30 |
| 2019-21  |     4048 |      4532 |      3991 |        57 |        542 |

### bm_ia

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2257 |      2331 |      2184 |        73 |        147 |
| 1980-89  |     4557 |      4657 |      4328 |       229 |        329 |
| 1990-99  |     6251 |      6359 |      5889 |       363 |        470 |
| 2000-09  |     5748 |      5979 |      5480 |       268 |        500 |
| 2010-18  |     4600 |      4627 |      4360 |       240 |        266 |
| 2019-21  |     4048 |      4483 |      3783 |       264 |        700 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2257 |      2295 |      2197 |        60 |         98 |
| 1980-89  |     4557 |      4467 |      4409 |       147 |         58 |
| 1990-99  |     6251 |      6143 |      6074 |       177 |         68 |
| 2000-09  |     5748 |      5690 |      5647 |       101 |         43 |
| 2010-18  |     4600 |      4555 |      4525 |        75 |         30 |
| 2019-21  |     4048 |      4532 |      3991 |        57 |        542 |

### operprof

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2071 |      2343 |      2037 |        34 |        307 |
| 1980-89  |     3990 |      4718 |      3938 |        53 |        780 |
| 1990-99  |     5376 |      6405 |      5264 |       112 |       1141 |
| 2000-09  |     5258 |      6085 |      5170 |        88 |        915 |
| 2010-18  |     4208 |      4679 |      4142 |        66 |        537 |
| 2019-21  |     3799 |      4554 |      3741 |        59 |        813 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2071 |      2275 |      2032 |        38 |        243 |
| 1980-89  |     3990 |      4374 |      3935 |        55 |        439 |
| 1990-99  |     5376 |      5925 |      5262 |       114 |        663 |
| 2000-09  |     5258 |      5533 |      5169 |        89 |        364 |
| 2010-18  |     4208 |      4390 |      4142 |        66 |        249 |
| 2019-21  |     3799 |      4294 |      3740 |        59 |        554 |

### cfp

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1703 |      1709 |      1633 |        70 |         76 |
| 1980-89  |     3999 |      3939 |      3617 |       382 |        322 |
| 1990-99  |     5757 |      6178 |      5666 |        91 |        512 |
| 2000-09  |     5389 |      5901 |      5319 |        70 |        582 |
| 2010-18  |     4605 |      4884 |      4546 |        59 |        338 |
| 2019-21  |     4085 |      4856 |      4032 |        53 |        824 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1703 |      1651 |      1629 |        74 |         22 |
| 1980-89  |     3999 |      3657 |      3614 |       385 |         43 |
| 1990-99  |     5757 |      5720 |      5664 |        93 |         55 |
| 2000-09  |     5389 |      5352 |      5318 |        71 |         35 |
| 2010-18  |     4605 |      4568 |      4545 |        59 |         23 |
| 2019-21  |     4085 |      4552 |      4031 |        54 |        520 |

### cfp_ia

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1703 |      1709 |      1633 |        70 |         76 |
| 1980-89  |     3999 |      3939 |      3617 |       382 |        322 |
| 1990-99  |     5757 |      6178 |      5666 |        91 |        512 |
| 2000-09  |     5389 |      5901 |      5319 |        70 |        582 |
| 2010-18  |     4605 |      4884 |      4546 |        59 |        338 |
| 2019-21  |     4085 |      4856 |      4032 |        53 |        824 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1703 |      1651 |      1629 |        74 |         22 |
| 1980-89  |     3999 |      3657 |      3614 |       385 |         43 |
| 1990-99  |     5757 |      5720 |      5664 |        93 |         55 |
| 2000-09  |     5389 |      5352 |      5318 |        71 |         35 |
| 2010-18  |     4605 |      4568 |      4545 |        59 |         23 |
| 2019-21  |     4085 |      4552 |      4031 |        54 |        520 |

### pchcapx_ia

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2108 |      1950 |      1878 |       230 |         73 |
| 1980-89  |     3964 |      3993 |      3664 |       300 |        329 |
| 1990-99  |     5261 |      5199 |      4751 |       509 |        447 |
| 2000-09  |     5152 |      5170 |      4640 |       512 |        530 |
| 2010-18  |     4115 |      4328 |      4018 |        97 |        310 |
| 2019-21  |     3693 |      4112 |      3624 |        69 |        489 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2108 |      2184 |      2102 |         6 |         82 |
| 1980-89  |     3964 |      3979 |      3926 |        38 |         53 |
| 1990-99  |     5261 |      5248 |      5174 |        87 |         75 |
| 2000-09  |     5152 |      5155 |      5084 |        67 |         70 |
| 2010-18  |     4115 |      4099 |      4059 |        56 |         40 |
| 2019-21  |     3693 |      3894 |      3640 |        53 |        254 |

### chpmia

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2181 |      2192 |      2114 |        68 |         78 |
| 1980-89  |     4075 |      4374 |      4026 |        49 |        347 |
| 1990-99  |     5520 |      5909 |      5410 |       110 |        499 |
| 2000-09  |     5386 |      5863 |      5283 |       103 |        580 |
| 2010-18  |     4277 |      4509 |      4197 |        80 |        312 |
| 2019-21  |     3873 |      4287 |      3814 |        59 |        472 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2181 |      2131 |      2109 |        72 |         21 |
| 1980-89  |     4075 |      4069 |      4023 |        52 |         46 |
| 1990-99  |     5520 |      5461 |      5408 |       111 |         52 |
| 2000-09  |     5386 |      5316 |      5282 |       104 |         34 |
| 2010-18  |     4277 |      4215 |      4197 |        80 |         19 |
| 2019-21  |     3873 |      4012 |      3814 |        59 |        198 |

### chempia

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2184 |      2200 |      2116 |        68 |         84 |
| 1980-89  |     4079 |      4428 |      4029 |        49 |        399 |
| 1990-99  |     5554 |      6058 |      5443 |       111 |        615 |
| 2000-09  |     5403 |      5952 |      5295 |       108 |        657 |
| 2010-18  |     4283 |      4643 |      4198 |        85 |        445 |
| 2019-21  |     3930 |      4527 |      3870 |        61 |        657 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2184 |      2139 |      2112 |        72 |         27 |
| 1980-89  |     4079 |      4117 |      4026 |        53 |         91 |
| 1990-99  |     5554 |      5586 |      5441 |       113 |        144 |
| 2000-09  |     5403 |      5390 |      5294 |       109 |         96 |
| 2010-18  |     4283 |      4334 |      4198 |        85 |        137 |
| 2019-21  |     3930 |      4232 |      3869 |        61 |        363 |

### ep

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2378 |      2467 |      2378 |         0 |         89 |
| 1980-89  |     4613 |      4978 |      4579 |        35 |        399 |
| 1990-99  |     6298 |      6772 |      6212 |        86 |        560 |
| 2000-09  |     5770 |      6317 |      5700 |        70 |        617 |
| 2010-18  |     4616 |      4898 |      4556 |        59 |        341 |
| 2019-21  |     4093 |      4865 |      4040 |        53 |        825 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     2378 |      2398 |      2374 |         5 |         25 |
| 1980-89  |     4613 |      4628 |      4575 |        38 |         53 |
| 1990-99  |     6298 |      6268 |      6210 |        88 |         58 |
| 2000-09  |     5770 |      5736 |      5699 |        71 |         37 |
| 2010-18  |     4616 |      4579 |      4556 |        59 |         23 |
| 2019-21  |     4093 |      4560 |      4039 |        54 |        521 |

### grcapx

**Before (final_panel)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1860 |      1879 |      1707 |       153 |        172 |
| 1980-89  |     3553 |      3594 |      3287 |       266 |        307 |
| 1990-99  |     4691 |      4718 |      4283 |       407 |        435 |
| 2000-09  |     4813 |      4873 |      4320 |       492 |        552 |
| 2010-18  |     3913 |      4197 |      3844 |        68 |        353 |
| 2019-21  |     3605 |      3953 |      3542 |        63 |        411 |

**After (annual.parquet)**
| period   |   ds_avg |   pan_avg |   matched |   ds_only |   pan_only |
|:---------|---------:|----------:|----------:|----------:|-----------:|
| 1965-79  |     1860 |      2008 |      1854 |         5 |        154 |
| 1980-89  |     3553 |      3580 |      3518 |        35 |         62 |
| 1990-99  |     4691 |      4696 |      4606 |        85 |         91 |
| 2000-09  |     4813 |      4852 |      4747 |        66 |        104 |
| 2010-18  |     3913 |      3930 |      3857 |        56 |         73 |
| 2019-21  |     3605 |      3702 |      3553 |        52 |        149 |
