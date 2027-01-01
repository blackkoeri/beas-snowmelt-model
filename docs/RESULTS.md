# Results for the upper Beas basin, 2014 to 2020

Flow data: Bhakra Beas Management Board (BBMB), used for an educational project. Only plots
and summary figures are shown. The daily records are not published here.

## Accuracy

The model was calibrated on 2014 to 2018. The average of those five parameter sets was then
tested on 2019 and 2020, which were not used for calibration.

| Year | Use | R² | Volume difference | Measured peak, m³/s | Computed peak, m³/s |
|---|---|---|---|---|---|
| 2014 | calibration | 0.76 | +8.1 % | 1,014 on 28 July | 1,108 on 17 August |
| 2015 | calibration | 0.65 | +12.0 % | 1,045 on 11 August | 1,061 on 13 July |
| 2016 | calibration | 0.77 | +10.7 % | 1,150 on 5 August | 744 on 7 August |
| 2017 | calibration | 0.74 | +7.8 % | 1,094 on 19 July | 1,238 on 19 July |
| 2018 | calibration | 0.71 | +8.3 % | 1,223 on 14 August | 1,060 on 29 July |
| 2019 | validation | 0.73 | +4.7 % | 2,556 on 19 August | 1,692 on 19 August |
| 2020 | validation | 0.81 | +11.7 % | 906 on 23 August | 925 on 15 August |

| Average | R² |
|---|---|
| Calibration, 2014 to 2018 | 0.73 |
| Validation, 2019 and 2020 | 0.77 |

R² is 1 for a perfect match. A positive volume difference means the model computed less water
than was measured. Each year starts from its first measured flow. One unbroken run over all
seven years gives an R² of 0.72.

Results are from the January 2027 version of the model.

## Average calibrated parameters

Degree-day factor 0.50 cm per °C per day, critical temperature 0.4 °C, lag 18 hours,
recession x = 1.08 and y = 0.077.

| Season | Cs (snow) | Cr (rain) |
|---|---|---|
| December to February | 0.24 | 0.49 |
| March to May | 0.24 | 0.30 |
| June to August | 0.46 | 0.88 |
| September to November | 0.92 | 0.70 |

## Check against WinSRM

With the same saved inputs and parameters, the daily flows from Python and WinSRM agree to
within 2 m³/s for 2015, 2017 and 2018. For 2014, 2016, 2019 and 2020, the saved
inputs and outputs appear to come from different runs, so they cannot be compared directly. For 2014 and 2016, starting from WinSRM's own printed melt and
rain tables brings the two within 4 m³/s.

## Flow plots

![Measured and computed flow, 2014](results/beas-2014.png)

![Measured and computed flow, 2015](results/beas-2015.png)

![Measured and computed flow, 2016](results/beas-2016.png)

![Measured and computed flow, 2017](results/beas-2017.png)

![Measured and computed flow, 2018](results/beas-2018.png)

![Measured and computed flow, 2019](results/beas-2019.png)

![Measured and computed flow, 2020](results/beas-2020.png)

## Snow cover

MODIS snow cover in each elevation band. Three days (15 October 2016,
16 October 2017 and 16 October 2018) are interpolated in this plot. This is not done in the
model run, where it would change R² by less than 0.001.

![Snow cover by elevation band](results/beas-snow-zones.png)

## Limits

- The model computed too little water in every year.
- The August 2019 flood is underestimated by about a third.
- The calibration stopped at its step limit. A longer search from another starting point
  changed R² by 0.001 or less.
- Two validation years are a small test.
