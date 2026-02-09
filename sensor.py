# coding=utf-8

"This file defines the sensor class"
import datetime
import logging
import os.path

import numpy as np
from sklearn.linear_model import LinearRegression
import seaborn as sns
import matplotlib.pyplot as plt

from logging_functions import make_logger

class Sensor:
    "This is the class for sensors, to store their measurements"

    def __init__(self, sid, channel, lcolor, settings, s=None, debug=False):
        "Initialize with the serial number (sid) and empty arrays for time and humidity measurements"
        self.sid = sid # Serial number
        self.timearr = np.array([]) # Array to store measurement time
        self.humidity = np.array([]) # Array for the humidity measurements
        self.humidity_err = np.array([]) # Array for the error in humidity
        self.channel = int(channel) # Channel where the sensor is attached
        self.linecolor = lcolor # Color of the line for given sensor in plot
        self.peaktime = 0
        self.intercept = 0
        self.slope = 0
        self.rising_humid = np.array([])
        self.decreasing_humid = np.array([])

        # Get the settings
        self.slope_threshold = float(settings['slope_threshold'])
        self.intercept_threshold = float(settings['intercept_threshold'])
        self.regline_threshold = float(settings['regline_threshold'])
        self.reference_threshold = float(settings['ref_threshold'])
        self.hyst_threshold = float(settings['hyst_threshold'])
        self.r2_threshold = float(settings['r2_threshold'])

        # Set the calibration passed to false for now
        self.test_passed = False
        self.pass_line = False
        self.pass_hyst = False
        self.pass_regline = False
        self.pass_reference = False
        self.pass_reference_low = None
        self.pass_reference_high = None
        self.pass_r2 = False
        self.test_result = 'NOGO'

        # Set the properties for checking the results
        self.slope = None
        self.maxdiff_ref = None
        self.maxdiff_ref_high = None
        self.maxdiff_ref_low = None
        self.maxdiff_regline = None
        self.hyst_max = None
        self.r2 = None
        self.code = '00000'

        # Set the socket for sensor if using digital sensors
        self.sock = s

        # Make logging file for the sensor
        self.logger = make_logger(sid)

        # Use the debug mode?
        self.debug = debug


    def update_measurements(self, mtime, humidity, humidity_err=0):
        "Update the measurements"
        self.timearr = np.append(self.timearr, mtime)
        self.humidity = np.append(self.humidity, humidity)
        self.humidity_err = np.append(self.humidity_err, humidity_err)

    def update_peaktime(self, ptime):
        self.peaktime = ptime

    def get_humidity(self):
        "Get the humidity"
        return self.humidity

    def get_timearray(self):
        "Get the time"
        return self.timearr

    def get_sid(self):
        "Get the sensor serial number"
        return self.sid

    def get_channel(self):
        "Get the number of the sensor (1..15)"
        return self.channel

    def update_sid(self, sid):
        "Change the serial number"
        self.sid = sid

    def process_results(self, reference, hyst_test=True):
        #Todo: Prosessoidaan mittaustulokset k.o. sensorille
        print(f'Käsitellään tulokset sensorille {self.sid}')
        #print(f'Hyst_test value is {hyst_test}')

        # Find the turning point (when the humidity is at it's highest)
        max_humidity = np.max(reference)

        self.logger.info(f'\nKäsitellään anturia {self.sid}')
        # Do the hysteresis test if chosen so
        if hyst_test:
            # Find the rising and decreasing parts oh humidities
            #print(self.peaktime)
            #print(self.timearr)
            #print(self.humidity)
            #print(self.humidity[self.timearr < self.peaktime])
            self.logger.info('Tehdään hystereesis-testi')

            self.rising_humid = rising_humid = self.humidity[self.timearr < self.peaktime]
            self.decreasing_humid = decreasing_humid = self.humidity[self.timearr > self.peaktime]

            infomsg = (f'Rising humidity: {rising_humid}\n'
                       f'{26*" "}Decreasing humidity: {decreasing_humid}\n')
            self.logger.info(infomsg)

            # NP Argmax perusteinen
            self.rising_humid = rising_humid = self.humidity[:np.argmax(reference)]
            self.decreasing_humid = decreasing_humid = self.humidity[np.argmax(reference)+1:]

            infomsg = (f'Rising humidity from argmax: {rising_humid}\n'
                       f'{26 * " "}Decreasing humidity from argmax: {decreasing_humid}\n')
            self.logger.info(infomsg)
            rising_humid_ref = reference[self.timearr < self.peaktime]
            #rising_humid_ref = reference[:np.argmax(reference)]
            decreasing_humid_ref = reference[self.timearr > self.peaktime]

            # NP argmax perusteinen
            rising_humid_ref = reference[:np.argmax(reference)]
            # rising_humid_ref = reference[:np.argmax(reference)]
            decreasing_humid_ref = reference[np.argmax(reference)+1:]

            # Hysteresis: Take the rising humidity except the last element (this point is not calibrated for decreasing humdidity)
            # and the decreasing humidity in reverse order (-> then the calibration points match)
            # hyst_max = np.max(np.abs(rising_humid[0:-1] - decreasing_humid[::-1]))

            hyst = rising_humid - decreasing_humid[::-1]
            self.hyst_max = hyst_max = np.max(np.abs(hyst))

            max_hyst_rising = rising_humid[np.argmax(hyst)]
            ref_hyst_max = reference[self.humidity == max_hyst_rising]

            self.logger.info(f'Hyst max: {hyst_max} pisteessä {max_hyst_rising} jolloin ref anturi: {ref_hyst_max}')

            #self.pass_hyst = pass_hyst = self.hyst_max < self.hyst_threshold
            self.pass_hyst = pass_hyst = False


            if self.debug:

                datenow = datetime.datetime.now()

                if len(reference) == len(hyst):
                    fig, ax = plt.subplots()
                    ax.plot(reference, hyst)

                    if not os.path.isdir('../logs/debug'):
                        os.mkdir('../logs/debug')
                    if not os.path.isdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}'):
                        os.mkdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}')
                    if not os.path.isdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}'):
                        os.mkdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}')

                    fig.savefig(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}/Hyst_{self.sid}')

                else:
                    infomsg = f'Hyst: {hyst}\n{26*""}Ref:  {reference}'
                    self.logger.info(infomsg)

        else:
            rising_humid = self.humidity
            rising_humid_ref = reference

            decreasing_humid = np.array([])
            decreasing_humid_ref = np.array([])

            hyst_max = np.nan

            self.pass_hyst = pass_hyst = True


        # Koko data
        x,y = reference, self.humidity
        polyfit, residuals, _, _, _ = np.polyfit(x, y, 1, full=True)

        self.slope = slope = polyfit[0]
        self.intercept = intercept = polyfit[1]

        self.r2 = r2 = 1 - (residuals / (np.sum((y - np.mean(y))**2)))[0]

        self.logger.info(f'Sensorin {self.sid} a = {self.intercept} ja b = {self.slope}; r2 = {self.r2}')

        # TODO: Nousevalle osalle; tarkastele maksimierotus pns-suorasta (lineaarisuus)

        # Take the rising part of the humidity, including the peak (not similar to the hysteresis)
        rising_humid_reg = self.humidity[:np.argmax(reference) + 1]
        rising_humid_ref_reg = reference[:np.argmax(reference) + 1]

        self.logger.info(f'Points used to fit line rising: {rising_humid_reg}')
        self.logger.info(f'And the reference: {rising_humid_ref_reg}')

        slope_rising, intercept_rising = np.polyfit(rising_humid_ref_reg, rising_humid_reg, 1)
        regression_line = slope_rising * rising_humid_ref_reg + intercept_rising
        self.maxdiff_regline = maxdfiff_regline = np.max(np.abs(rising_humid_reg - regression_line))

        self.logger.info(f'Nousevalle osalle {self.sid} a = {intercept_rising} ja b = {slope_rising}')

        if self.debug:

            datenow = datetime.datetime.now()

            if not os.path.isdir('../logs/debug'):
                os.mkdir('../logs/debug')
            if not os.path.isdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}'):
                os.mkdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}')
            if not os.path.isdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}'):
                os.mkdir(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}')

            fig, ax = plt.subplots()

            ax.plot(rising_humid_ref_reg, rising_humid_reg, linestyle='', marker='*', label='anturin arvot')
            ax.plot(rising_humid_ref_reg, regression_line, linestyle='-', marker='', label='PNS-suora', color='k')

            ax.text(45, np.mean(rising_humid), f'y = {self.slope:.2f}x + {self.intercept:.2f}')
            ax.legend()

            fig.savefig(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}/Regline_{self.sid}')

            diffs = (rising_humid_reg - regression_line)

            fig, ax = plt.subplots()
            ax.plot(rising_humid_ref_reg, diffs, marker='*', linestyle='')
            ax.axhline(0, color='k')

            fig.savefig(f'../logs/debug/{datenow.strftime("%Y-%m-%d_%H-%M")}/{self.sid}/Regline_{self.sid}_diff')
            ax.plot()

        # Suurin ero referenssiin alueella 40- 90:
        hrange = (reference >= 40) & (reference < 90)
        self.diff = self.humidity - reference

        self.maxdiff_ref_low = self.diff[hrange][np.argmax(np.abs(self.diff[hrange]))]
        #self.maxdiff_ref_low = maxdiff_ref_low = np.max(np.abs((self.diff[hrange])))

        infomsg = f'Humidities low: {reference[hrange]}'
        self.logger.info(infomsg)

        infomsg = f'And corresponding diffs: {np.abs(self.diff[hrange])}'
        self.logger.info(infomsg)

        self.logger.info(f'Highest diff below 90 is {self.maxdiff_ref_low}')

        hrange = (reference >= 90)
        self.maxdiff_ref_high = self.diff[hrange][np.argmax(np.abs(self.diff[hrange]))]

        # Does the sensor pass the test:
        self.pass_line = pass_line = (np.abs(self.slope - 1) < self.slope_threshold) and (np.abs(self.intercept) < self.intercept_threshold)
        self.pass_regline = pass_regline = self.maxdiff_regline < self.regline_threshold
        #self.pass_reference = pass_reference = ((np.abs(self.maxdiff_ref_low) < self.reference_threshold) &
        #                                        (np.abs(self.maxdiff_ref_high) < self.reference_threshold))
        self.pass_reference_low = pass_ref_low = np.abs(self.maxdiff_ref_low) < self.reference_threshold
        self.pass_reference_high = pass_ref_high = np.abs(self.maxdiff_ref_high) < self.reference_threshold
        self.pass_r2 = pass_r2 = self.r2 > self.r2_threshold

        if hyst_test:
            self.pass_hyst = pass_hyst = self.hyst_max < self.hyst_threshold
        else:
            self.pass_hyst = pass_hyst = True

        # If all the tests are passed, set test_passed to true
        tests = [pass_r2, pass_hyst, pass_regline, pass_ref_low, pass_ref_high]
        self.code = ''.join([str(int(x)) for x in tests])

        if all(tests):
            self.test_passed = True
            self.test_result = 'GO'


    def save_results(self, location, ax, meastype, reference):
        "Save the results in specified location"

        fobject = open(f'{location}/{self.sid}','w+')
        fobject.write(f'Tulokset anturille {self.sid}\n')
        fobject.write((f'A: {self.intercept:.1f} \t B: {self.slope:.3f} \t N: {len(reference)}\t R2: {self.r2:.3f}\n'
                       .replace('.', ',')))
        fobject.write(f'Suurin ero vertailuanturiin 1: {self.maxdiff_ref_low:.1f} %RH\n'
                      .replace('.', ','))
        fobject.write(f'Suurin ero vertailuanturiin 2: {self.maxdiff_ref_high:.1f} %RH\n'
                      .replace('.', ','))
        fobject.write(f'Suurin sallittu ero: {self.reference_threshold:.1f} %RH'
                      .replace('.', ','))
        fobject.write('\n\n')

        if self.hyst_max:
            fobject.write(f'Suurin hystereesis: {self.hyst_max:.1f} %RH\n'
                          .replace('.', ','))
            fobject.write(f'Suurin sallittu hystereesis: {self.hyst_threshold:.1f} %RH'
                          .replace('.', '.'))
            fobject.write('\n\n')
        fobject.write(f'Suurin ero omaan pns-suoraan: {self.maxdiff_regline:.1f} %RH\n'
                      .replace('.', ','))
        fobject.write(f'Suurin sallittu ero: {self.regline_threshold:.1f} %RH'
                      .replace('.', ','))
        fobject.write('\n\n')

        fobject.write(f'Tulos: {self.test_result}\n\n')
        #fobject.write(f'Kalibrointipisteet: {self.humidity}\n')

        if meastype == 'L':
            unit = '°C'
        else:
            unit = '%RH'

        fobject.write(f'{unit:>5}| Anturi | Ero\n')
        for ref, sensorh, diff in zip(reference, self.humidity, self.diff):
            fobject.write(f'{ref:>5.1f}|{sensorh:>8.1f}|{diff:>5.1f}\n'.replace('.', ','))



        fobject.close()

        rising = self.timearr < self.peaktime
        decreasing = self.timearr > self.peaktime

        diff_to_ref = self.humidity - reference

        fig, ax = plt.subplots()

        # Plotataan data
        # Ero referenssiin
        diff_to_ref = self.humidity - reference
        rising = self.timearr <= self.peaktime
        decreasing = self.timearr >= self.peaktime
        peak = self.timearr == self.peaktime

        ax.plot(reference[:np.argmax(reference)+1], diff_to_ref[:np.argmax(reference)+1], marker='o', color='crimson', label='Nouseva')
        ax.plot(reference[np.argmax(reference):], diff_to_ref[np.argmax(reference):], marker='o', color='steelblue', label='Laskeva')
        ax.plot(reference[np.argmax(reference)], diff_to_ref[np.argmax(reference)], marker='o', color='k')

        ax.set_xlabel('Kosteus [%RH]')
        ax.set_ylabel('Ero vertailuanturiin [%RH]')

        ax.set_title(f'Anturi {self.sid}')

        ax.axhline(0, color='gray', linestyle='-')

        ax.legend()

        lims = ax.get_ylim()
        if (lims[-1] - lims[0]) < 5:
            if (np.min(diff_to_ref) > -2.5) & (np.max(diff_to_ref) < 2.5):
                ax.set_ylim(-2.5, 2.5)
            elif np.min(diff_to_ref) < -2.5:
                lim_min = 1.1*np.min(diff_to_ref)
                lim_max = lim_min + 5
                ax.set_ylim(lim_min, lim_max)
            else:
                lim_max = 1.1*np.max(diff_to_ref)
                lim_min = lim_max - 5
                ax.set_ylim(lim_min, lim_max)

        fig.savefig(f'{location}/{self.sid}.png', dpi=400)

        plt.close()
        self.logger.info(f'Saving figure to location {location}/{self.sid}_2\n{30*""}\n')

        #ax.legend()

    def write_correction_equation(self):
        corr_eq = f'{self.sid}: {self.slope:.1f}x {["+" if self.intercept > 0 else "-"][0]} {np.abs(self.intercept):.1f}'
        return corr_eq

    def plot_data(self, ax):
        "Function to plot the data of the sensor during the run!"
        ax.plot(self.timearr, self.humidity, "*", color=self.linecolor, label=self.sid)
        ax.set_xlabel('Aika [s]')
        ax.set_ylabel('Suhteellinen kosteus [%RH]')

        # Ero referenssiin
        #diff_to_ref = self.humidity - reference
        #rising = self.timearr <= self.peaktime
        #decreasing = self.timearr >= self.peaktime
        #peak = self.timearr == self.peaktime


        #ax.plot(reference[rising], diff_to_ref[rising], marker='o', color='crimson', label='Nouseva')
        #ax.plot(reference[decreasing], diff_to_ref[decreasing], marker='o', color='steelblue', label='Laskeva')
        #x.plot(reference[peak], diff_to_ref[peak], marker='o', color='k')

        #ax.set_xlabel('Kosteus [%RH]')
        #ax.set_ylabel('Ero vertailuanturiin [%RH]')

        #ax.set_title(f'Anturi {self.sid}')

        #ax.axhline(0, color='gray', linestyle='-')

        #ax.legend()



if __name__ == '__main__':


    test_path = '/home/laitinea/Documents/Kalibrointisofta/Data_esimerkki.DAT'
    hyva_path = '/home/laitinea/Documents/Kalibrointisofta/HYVÄ.txt'
    huono_path = '/home/laitinea/Documents/Kalibrointisofta/HUONO.txt'
    def create_data(n=None, path=None, skip=14):

        if n:
            tarr = np.arange(0, 2*n, 1) + 1
            humid = np.abs(tarr - np.median(tarr))

            humid_m = np.abs(humid - np.max(humid)) + (np.random.rand(2*n) - 0.5)
            reference = np.abs(humid - np.max(humid))

            peaktime = n + 0.5

        elif path:
            print('Reading from file')
            # Luetaan testidataa
            #test_path = '/home/laitinea/Documents/Kalibrointisofta/Data_esimerkki.DAT'

            with open(path) as fobj:
                lines = fobj.readlines()[skip:]

            tarr = np.arange(len(lines))
            humid_m = np.array([float(x.split()[1].replace(',', '.')) for x in lines])
            reference = np.array([float(x.split()[0].replace(',', '.')) for x in lines])

            peaktime = tarr[np.argmax(reference)]

        else:
            print('Give n or path!')

            return 0

        return tarr, humid_m, reference, peaktime


    for i, path, skip in (zip(['J4060014', 'J1', 'J2'], [test_path, hyva_path, huono_path], [14,1,1])):
        settings = {'slope_threshold': 0.1,
                    'intercept_threshold': 10,
                    'regline_threshold': 3,
                    'ref_threshold': 4,
                    'hyst_threshold': 3,
                    'r2_threshold': 0.995}

        testsensor = Sensor(i, 1, 'r', settings)



        n = 100
        testsensor.timearr, testsensor.humidity, reference, peaktime = create_data(path=path, skip=skip)
        testsensor.peaktime = peaktime

        #testsensor.timearr = [1,2,3,4,5,6,7,8,9]
        #testsensor.humidity = [30.2, 35.1, 40.1, ]

        fig, ax = plt.subplots()
        testsensor.process_results(reference=reference, hyst_test=True)
        testsensor.save_results('/home/laitinea/Documents/Kalibrointisofta/tulosteen_testit', ax, 'H', reference)

        #fig.savefig('')
        #testsensor.plot_data(ax, reference)
        #plt.show()

    # Luetaan testidataa
    test_path = '/home/laitinea/Documents/Kalibrointisofta/Data_esimerkki.DAT'

    with open(test_path) as fobj:
        lines = fobj.readlines()[14:]

    tarr = np.arange(len(lines))
    humid_m = [float(x.split()[1].replace(',', '.')) for x in lines]
    ref = [float(x.split()[0].replace(',', '.')) for x in lines]
