# coding=utf-8

import tkinter as tk
import pygubu
import matplotlib
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure
import matplotlib.pyplot as plt
import numpy as np
import time
import datetime
import os
from multiprocessing import Process, Pool
from functools import partial
import logging

from agile_functions import measure, close_agilent_connection
from moxa_functions import measure_digital
from get_reference_measurement import get_reference_measurement, get_reference_measurement_lmode
matplotlib.use('TkAgg')


# Make function to update the measurement on sensor; These can be run paraller
def measure_sensor(port, sensors, mtime_init):
    sensor = sensors[port]
    sid, temp, RH, tempe, RHe = measure_digital(sensor.sock, N=5)
    mtime = time.time() - mtime_init
    return port, (RH, temp, RHe, tempe)

"This file defines the CalibSoftware class"

class CalibSoftware:
    """
    The class for the UI of the software. Takes the settings-variable from the init_functions that determines the
    settings used for the calibration procedure
    """

    # Initialize:
    def __init__(self, master, settings):
        # Alustus komentoriviltä ensin:

        # Initialize the UI elements
        self.master = master
        self.builder = builder = pygubu.Builder()
        builder.add_from_file('calibsoftware.ui')

        # Connect the buttons
        self.builder.connect_callbacks(self)

        # Get the correction factors and sensors from the settings
        self.a = float(settings['a'])
        self.b = float(settings['b'])
        self.sensors = settings['sensors']
        self.agile_inst = settings['agile_inst']
        self.lmode = settings['lmode']
        self.serial = settings['serial']
        self.save_folder = settings['save_folder']
        self.sensortype = settings['sensortype']
        self.meastype = settings['meastype']

        # Initialize the beginning and end and the step for the calibration points
        #self.calib_lowpoint = 25
        #print(settings.keys())
        self.calib_lowpoint = float(settings['lowpoint'])
        #self.calib_highpoint = 29
        self.calib_highpoint = float(settings['highpoint'])
        #self.calib_step = 1
        self.calib_step = float(settings['step'])
        self.next_calibpoint = self.calib_lowpoint
        self.calibration_points = np.array([])
        self.peaktime = 0
        self.peak_passed = None

        # Set hyst_test from setting file of analog, False if digital
        if(self.sensortype.lower() == 'a'):
            self.hyst_test = settings['hyst_test'] = True
        else:
            #print('Digianturit: hyst_test False')
            self.hyst_test = False

        print(f'During setup hyst_test is {self.hyst_test}')
        self.calibtype = settings['calibtype']

        # Initialize class variables: measurements for humidity and measurement
        # time and flag if drawing is on or not and the amount of iterations
        self.humidity = np.array([])
        self.reference = np.array([])
        self.temperature = np.array([])
        self.mtime = np.array([])
        self.drawing = False
        self.iterations = 0

        # Set the instance defined in buildMainwindow to None here:
        self.mainwindow = None
        self.fcontainer = None
        self.fcontainerTemp = None
        self.startButton = None
        self.quitButton = None
        self.measureButton = None
        self.readyButton = None
        self._frame = None
        self.figure = None
        self.canvas = None
        self.axes = None
        self.figureTemp = None
        self.canvasTemp = None
        self.axesTemp = None

        # Build the main window
        self.buildMainwindow()

        # Flag to check if measurements are done
        self.done = False

        # Flag to check if humidity is stable enough for digital measurements
        self.stable = False

        # Connect the buttons
        self.builder.connect_callbacks(self)

        # If measuring analog, disable measurement and ready button
        if(self.sensortype == 'A'):
            self.measureButton.config(state='disabled')
            self.readyButton.config(state='disabled')

        # To initalize the measurement time
        self.mtime_init = None

        # Initialize the time when reference is taken
        self.mtime_reference = np.array([])

        # Initialize counter to store every 100th measurement point
        self.meascounter = 99

        # Set logger
        self.logger = settings['logger']

        # Print first calibration point
        print(f'Ohjelma valmis kalibrointiin: ensimmäinen kalibrointipiste {self.next_calibpoint} %RH')

        self.logger.info('Ohjelman alustus valmis')

    # Build the main window of the measurement program
    def buildMainwindow(self):
        builder = self.builder
        master = self.master
        self.mainwindow = builder.get_object('mainwindow', master)
        self.fcontainer = fcontainer = builder.get_object('fcontainer', master)
        self.fcontainerTemp = fcontainerTemp = builder.get_object('fcontainerTemp', master)
        self.startButton = builder.get_object('startButton', master)
        self.readyButton = builder.get_object('readyButton', master)
        #sbstate = self.startButton['state']
        self.measureButton = builder.get_object('measureButton', master)
        self.quitButton = builder.get_object('quitButton', master)
        self._frame = None

        # Initialize the canvas for figure plotting
        # For humidity
        self.figure = fig = Figure(figsize=(5, 4), dpi=100)
        self.canvas = canvas = FigureCanvasTkAgg(fig, master=fcontainer)
        self.axes = axes = fig.add_subplot(111)
        axes.set_xlabel('Aika [s]')
        axes.set_ylabel('Kosteus [%RH]')
        #self.axes.set_xlim([0,50])
        #axes.set_ylim([0,30])
        canvas.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

        # Create legend
        for sensor in self.sensors.values():
            sensor.plot_data(self.axes)

        axes.legend(loc=9, bbox_to_anchor=(0.5, 1), ncol=8, prop={'size': 6})

        # For temperature
        self.figureTemp = figT = Figure(figsize=(5, 4), dpi=100)
        self.canvasTemp = canvasT = FigureCanvasTkAgg(figT, master=fcontainerTemp)
        self.axesTemp = axesTemp = figT.add_subplot(111)
        axesTemp.set_xlabel('Aika [s]')
        axesTemp.set_ylabel('Lämpötila [$^{\circ}$C]')
        canvasT.get_tk_widget().pack(side=tk.TOP, fill=tk.BOTH, expand=1)

        # Initialize the text box
        self.builder.tkvariables['HumidVar'].set("Kosteus:\nHajonta:")
        self.builder.tkvariables['TempVar'].set("Lämpötila:\nHajonta:")

    def get_measurement_analog(self):
        "Get the measurements from the agile and the reference and stores them into arrays"

        self.meascounter = self.meascounter + 1
        # Tässä tehdään lämpötilaplotti -> onko tarpeellinen
        measurement_t = np.random.rand()
        #self.temperature = np.append(self.temperature, measurement_t)

        mtime = time.time() - self.mtime_init
        #self.mtime = np.append(self.mtime, mtime)

        # Get the reference measurement and correct it with a and b
        if(self.lmode):
            ref_measurement, temp = (get_reference_measurement_lmode(self.serial))
        else:
            ref_measurement, temp = (get_reference_measurement(self.serial))

        # Jos ongelmia meas counterin kanssa, tämä toimii!
        #self.temperature = np.append(self.temperature, temp)
        #self.humidity = np.append(self.humidity, ref_measurement)

        # Meascounter; Jos ei toimi, kommentoi pois
        if (self.meascounter % 100) == 0:
            #print('\nNyt append!')
            self.mtime = np.append(self.mtime, mtime)
            self.temperature = np.append(self.temperature, temp)

            self.humidity = np.append(self.humidity, ref_measurement)

            self.meascounter = 0

        #print(f'\rKosteus {ref_measurement} %RH ja meascounter {self.meascounter}',end='')

        # Check if the peak has been passed
        #if (self.humidity.size > 10) and ((self.humidity[-10] > ref_measurement) and (self.peaktime == 0) and (ref_measurement > self.calib_lowpoint)):
        #if ((self.humidity[-1] > ref_measurement) or (ref_measurement >= self.calib_highpoint)) and (not self.peak_passed):
        #if (self.humidity[-1] > ref_measurement)  and (not self.peak_passed):
        #if ref_measurement >= self.calib_highpoint:
        #    print('\nHuippu ohitettu!')
        #    print(f'Aika: {mtime}')

            # Jos ongelmia käytä vain self.peaktime = mtime
            #self.peaktime = self.mtime[self.humidity == np.max(self.humidity)][0]
            #self.peaktime = self.mtime_reference[self.reference == np.max(self.reference)][0]
        #    self.peaktime = mtime

            #print(f'Humidity array on {self.humidity} ja mtime array on {self.mtime}')
            #print(f'Peaktime on {self.peaktime}')

            #self.peaktime = mtime
        #    self.peak_passed = True

            # If peak passed, change next calib point to same as before
        #    self.next_calibpoint = self.next_calibpoint - self.calib_step
        #    self.calib_step = -1*self.calib_step

        #    for sensor in self.sensors.values():
        #        sensor.update_peaktime(mtime)

            # Update measurement time again
         #   mtime = time.time() - self.mtime_init

        # If the reference measurement in close enough to the wanted calibration point
        # take measurement for each sensor (now tolerance 0.1 RH)
        # New! If the reference measurement has just passed the calibration point, take measurement

        #if(abs(ref_measurement - self.next_calibpoint) < 0.1):
        if ((ref_measurement > self.next_calibpoint) and (self.calib_step > 0)) or (
                (ref_measurement < self.next_calibpoint) and (self.calib_step < 0)):
            #self.humidity = np.append(self.humidity, ref_measurement)
            self.calibration_points = np.append(self.calibration_points, self.next_calibpoint)
            self.reference = np.append(self.reference, ref_measurement)
            self.mtime_reference = np.append(self.mtime_reference, mtime)
            print(f'\nKalibrointipiste {ref_measurement:.1f} %RH saavutettu')
            #print(f'Aika: {mtime:.2f}')

            # Tämä ei liene hirveän oleellinen, voi kommentoida pois jos ongelmia
            if((self.meascounter % 100) != 0):
                self.mtime = np.append(self.mtime, mtime)
                self.temperature = np.append(self.temperature, temp)

                self.humidity = np.append(self.humidity, ref_measurement)

            # Get measurement from agilent or create them if in local mode
            if(self.lmode):
                randpart = (0.05 - np.random.rand(len(self.sensors.values())) / 10) * np.arange(0, len(self.sensors.values()))**2
                measurements = randpart + ref_measurement
                #measurements = ((0.5 - np.random.rand(len(self.sensors.values()))) / 5) + ref_measurement
                errors = np.zeros(len(self.sensors.values()))
            else:
                measurements, errors = measure(self.agile_inst)

            for sensor in self.sensors.values():
                sensor.update_measurements(mtime, measurements[sensor.channel-1], errors[sensor.channel-1])

            #if(abs(ref_measurement - self.calib_highpoint) < 0.1):
            #if((ref_measurement > self.calib_highpoint) and (self.calib_step > 0)):
            #    self.calib_step = -1 * self.calib_step
            #else:
            #    self.next_calibpoint = self.next_calibpoint + self.calib_step

            self.next_calibpoint = self.next_calibpoint + self.calib_step
            print(f'Seuraava kalibrointipiste: {self.next_calibpoint} %RH')

            if (self.calib_step < 0) and (ref_measurement < self.calib_lowpoint) and (self.sensortype == 'A'):
                self.done = True
                #list(self.sensors.values())[0].process_results(self.reference)

        #if (self.humidity[-1] > ref_measurement)  and (not self.peak_passed):

        if (ref_measurement < (self.next_calibpoint - 2*self.calib_step)) and (ref_measurement > 90) and (not self.peak_passed):
        #if ref_measurement >= self.calib_highpoint:
            print('\nHuippu ohitettu')
            #print(f'Aika: {mtime}')


            # Jos ongelmia käytä vain self.peaktime = mtime
            #self.peaktime = self.mtime[self.humidity == np.max(self.humidity)][0]
            #self.peaktime = self.mtime_reference[self.reference == np.max(self.reference)][0]
            self.peaktime = peaktime = self.mtime[np.argmax(self.humidity)]
            #self.peaktime = mtime

            #print(f'Humidity array on {self.humidity} ja mtime array on {self.mtime}')
            #print(f'Peaktime on {self.peaktime}')

            #self.peaktime = mtime
            self.peak_passed = True

            # If peak passed, change next calib point to same as before
            self.next_calibpoint = self.next_calibpoint - 2*self.calib_step
            self.calib_step = -1*self.calib_step

            print(f'Seuraava kalibrointipiste: {self.next_calibpoint} %RH')
            for sensor in self.sensors.values():
                sensor.update_peaktime(peaktime)

            # Update measurement time again
            mtime = time.time() - self.mtime_init

        if (not self.done):
            self.master.after(10, self.get_measurement_analog)
        else:
            self.save_data()

    def get_measurement_digital(self):
        "Get measurements for digital sensors"

        self.meascounter = self.meascounter + 1
        # Get the humidity and time and append to vectors to save them
        RH, temp = (get_reference_measurement(self.serial))
        #self.humidity = np.append(self.humidity, ref_measurement)

        mtime = time.time() - self.mtime_init
        #self.mtime = np.append(self.mtime, mtime)

        measurement_t = np.random.rand()
        #self.temperature = np.append(self.temperature, temp)

        if (self.meascounter % 100) == 0:
            #print('\nNyt append!')
            self.mtime = np.append(self.mtime, mtime)
            self.temperature = np.append(self.temperature, temp)

            if self.meastype == 'K':
                self.humidity = np.append(self.humidity, RH)

            self.meascounter = 0

        # Make function to update the measurement on sensor; These can be run paraller
        """
        def measure_sensor(sid, sensors, mtime_init):
            sensor = sensors[sid]
            #print(f'Mitataan anturi {sensor.get_sid()}')
            sid, temp, RH = measure_digital(sensor.sock)
            mtime = time.time() - mtime_init
            #sensor.update_measurements(mtime, RH, 0)
            #print(f'Anturin kosteus {sensor.get_humidity()}')
            return sid, RH
        """
        if self.stable:


            # Flag stable back to false
            self.stable = False

            #print('Mitataan 10 kertaa')

            """""
            reference = np.array([])
            for i in range(10):
                # TODO! Correction
                RH_ref, temp_ref = (get_reference_measurement(self.serial))
                if(self.meastype == 'L'):
                    reference = np.append(temp_ref, ref_measurement)
                else:
                    reference = np.append(RH_ref, ref_measurement)

            self.reference = np.append(self.reference, reference.mean())
            """""
            RH_ref, temp_ref = (get_reference_measurement(self.serial))
            print(f'RH reference on {RH_ref}, temp reference on {temp_ref}')

            if (self.meastype == 'L'):
                print('Append RH_ref')
                self.reference = np.append(self.reference, temp_ref)
                print(f'Nyt self.reference on {self.reference}')
            else:
                print('Append temp_ref')
                self.reference = np.append(self.reference, RH_ref)
                print(f'Nyt self.reference on {self.reference}')

            self.mtime_reference = np.append(self.mtime_reference, mtime)

            # Update the sensor measurements

            if self.lmode:
                randpart = (0.05 - np.random.rand(len(self.sensors.values())) / 10) * np.arange(0, len(
                    self.sensors.values())) ** 2
                measurements = randpart + RH
                # measurements = ((0.5 - np.random.rand(len(self.sensors.values()))) / 5) + ref_measurement
                errors = np.zeros(len(self.sensors.values()))

                for sensor in self.sensors.values():
                    sensor.update_measurements(mtime, measurements[sensor.channel - 1], errors[sensor.channel - 1])
            else:
                #print('Mitataan anturit')
                #measurements, errors = measure(self.agile_inst)
                processes = []
                pool = Pool(processes = len(self.sensors.values()))
                results = pool.map(partial(measure_sensor, sensors=self.sensors, mtime_init = self.mtime_init),
                                    self.sensors.keys())
                pool.close()
                pool.join()

                #results = pool.map(partial(measure_sensor, sensors=self.sensors.values(), mtime_init=self.mtime_init), self.sensors.keys())
                for key, (RH, temp, RHe, tempe) in results:
                    print(f'Sensorin {key} lämpötila {temp} ja kosteus {RH}')
                    if(self.meastype == 'L'):
                        self.sensors[key].update_measurements(mtime, temp, 0)
                    else:
                        self.sensors[key].update_measurements(mtime, RH, 0)
                #print('Anturit mitattu')
                #for sensor in self.sensors.values():
                #    p = Process(target=measure_sensor, args=(sensor,))
                #    p.start()
                #for p in processes:
                #    p.join()

            self.measureButton.config(state='enabled')

            #for sensor in self.sensors.values():
        #        print(f'Anturi {sensor.get_sid()}, Kosteus {sensor.get_humidity()}')
            #for sensor in self.sensors.values():
            #    sensor.update_measurements(mtime, measurements[sensor.channel-1], errors[sensor.channel-1])

            # TODO: lisätäänkö virhe (reference.std esim.)

                #if(not self.lmode):
                #    measurements, errors = measure(self.agile_inst)
                #else:

        if not self.done:
            self.master.after(10, self.get_measurement_digital)
        else:
            print('Valmis, tallennetaan data!')
            self.save_data()

        return

    def draw(self):
        "Draw the plot in real time"

        self.axes.plot(self.mtime, self.humidity, 'k-', linewidth=1)

        if self.meastype == 'K':
            for sensor in self.sensors.values():
                sensor.plot_data(self.axes)
        self.canvas.draw()

        self.axesTemp.plot(self.mtime, self.temperature, 'r-')

        if self.meastype == 'L':
            for sensor in self.sensors.values():
                sensor.plot_data(self.axesTemp)
        self.canvasTemp.draw()

        # Recall function every second
        if not self.done:
            self.master.after(1000, self.draw)

    def update_messagebox(self):
        "Update the humidity and temperature message"

        if self.sensortype == 'A':
            humid_std = np.std(self.humidity[-np.min([300, len(self.humidity)]):])
            textstring_humid = f"Kosteus: {self.humidity[-1]:.2f} %\nHajonta: {humid_std:.3f} %"
            #self.builder.tkvariables['HumidVar'].set(f"Kosteus: {self.humidity[-1]:.2f} %")
            self.builder.tkvariables['HumidVar'].set(textstring_humid)

        if self.sensortype == 'D':
            temp_std = np.std(self.temperature[-np.min([300, len(self.temperature)]):])
            textstring_temp = f"Lämpötila: {self.temperature[-1]:.2f} °C\nHajonta: {temp_std:.3f} °C"
            #self.builder.tkvariables['TempVar'].set(f"Lämpötila: {self.temperature[-1]:.2f} °C")
            self.builder.tkvariables['TempVar'].set(textstring_temp)

            if self.meastype == 'K':
                humid_std = np.std(self.humidity[-np.min([300, len(self.humidity)]):])
                textstring_humid = f"Kosteus: {self.humidity[-1]:.2f} %\nHajonta: {humid_std:.3f} %"
                # self.builder.tkvariables['HumidVar'].set(f"Kosteus: {self.humidity[-1]:.2f} %")
                self.builder.tkvariables['HumidVar'].set(textstring_humid)

        if not self.done:
            self.master.after(10, self.update_messagebox)

    def save_data(self):
        print('Käsitellään ja tallennetaan tulokset')

        datenow = datetime.datetime.now().strftime('%d_%m_%y-%H%M')
        #datenow = datetime.datetime.now().strftime('%Y%m%d')

        # Make the folder
        if self.meastype == 'L':
            location = f'{self.save_folder}/{datenow}_Lämpötila'
        else:
            location = f'{self.save_folder}/{datenow}_Kosteus'

        # Name the folder based on if it's beginning or end calibration
        if self.calibtype == 'A':
            location = location +'_Alku'
        else:
            location = location + '_Loppu'

        # Create a folder for the run
        if not os.path.isdir(location):
            os.mkdir(location)


        passed_sensors = []
        not_passed_sensors = []

        # If beginning calibration, save the regression for each sensor in one file
        #if self.calibtype == 'A':
        #    fobject = open(f'{location}/Kertoimet.txt', 'w+')

        # Save data for each sensor
        fobject_sensor_conclusion = open(f'{location}/Antureiden_yhteenveto.txt', 'w+')

        fobject_sensor_conclusion.write('Yhteenveto anturien tuloksista\n\n')
        fobject_sensor_conclusion.write('Kanava |  Anturi  |   A  |  B   | R2  |  Hyst |  Lin |  Ero 1 |  Ero 2 | Koodi | Tulos\n')

        for sensor in self.sensors.values():

            # Process the results for given sensor
            #print(f'Hyst test is {self.hyst_test}')
            sensor.process_results(self.reference, hyst_test=self.hyst_test)

            # Create a figure to plot the results
            fig, ax = plt.subplots()

            # Save the results
            sensor.save_results(location, ax, self.meastype, self.reference)

            plt.close()

            template = '{:>7}|{:^10}|{:5.1f} |{:4.3f} |{:5.3f}|{:+6.1f} |{:5.1f} |{:+7.1f} |{:+7.1f} |{:^7}|{:^6}\n'
            #for i, sens in sensors.items():
            fobject_sensor_conclusion.write(template.format(sensor.channel,
                                                                  sensor.sid,
                                                                  sensor.intercept,
                                                                  sensor.slope,
                                                                  sensor.r2,
                                                                  sensor.hyst_max,
                                                                  sensor.maxdiff_regline,
                                                                  sensor.maxdiff_ref_low,
                                                                  sensor.maxdiff_ref_high,
                                                                  sensor.code,
                                                                  sensor.test_result))

            # Make a list of sensor that passed the test and the sensors that didn't
            if sensor.test_passed:
                passed_sensors.append(sensor.sid)
            else:
                not_passed_sensors.append(sensor.sid)

            # Write down the sensor information in the conclusions file
            #for thresho in [sensor.get_sid(), sensor.maxdiff_regline, sensor.hyst_max, sensor.maxdiff_ref]:
            #    print(thresho)

            #fobject_sensor_conclusion.write(f'{sensor.get_sid():^7}|'
            #                                f'{sensor.maxdiff_regline:^14.2f}|'
            #                                f'{sensor.hyst_max:^13.2f}|'
            #                                f'{sensor.maxdiff_ref_high::^9.2f}|')
            #if sensor.test_passed:
            #    fobject_sensor_conclusion.write(f'{"GO":^6}\n')
            #else:
            #    fobject_sensor_conclusion.write(f'{"NOGO":^6}\n')

        # Make figure of reference measurement
        fig, ax = plt.subplots()

        ax.set_xlabel('Aika [s]')
        #print(self.mtime_reference)
        #print(self.reference)
        ax.plot(self.mtime_reference, self.reference, 'k-')
        if self.meastype == 'K':
            ax.set_ylabel('Kosteus [%]')
        else:
            ax.set_ylabe('Lämpötila [°C]')

        fig.savefig(f'{location}/vertailuanturi.png', dpi=400)

        # Save summary of the run
        with open(f'{location}/Mittauspisteet.txt', 'w+') as fobject:
            fobject.write(f'Kosteus | Aika \n')
            for RH, T in zip(self.reference, self.mtime_reference):
                fobject.write(f'{RH:>5.1f}|{T:>8.1f}\n'.replace('.', ','))

        #fobject.write(f'Testin läpäisi: {",".join(passed_sensors)}\n')
        #fobject.write(f'Testiä ei läpäissyt: {",".join(not_passed_sensors)}\n')

        #
        #if(self.meastype == 'L'):
        #    fobject.write(f'Kalibrointipisteet: {"°C, ".join(map("{:.2f}".format, self.reference))}°C')
        #else:
        #    fobject.write(f'Kalibrointipisteet: {"%RH, ".join(map("{:.2f}".format, self.reference))}%RH')

        print('Valmis')
        #self.master.quit()


    def on_start_button_click(self):
        "Start the calibration program"
        self.mtime_init = time.time()

        # Disable the start button
        self.startButton.config(state='disabled')

        self.drawing = True
        self.draw()

        if self.sensortype == 'A':
            self.get_measurement_analog()
        else:
            self.get_measurement_digital()

        self.update_messagebox()

        #if(self.lmode):
        #    self.generate_measurement()
        #else:
        #    self.get_measurement()

        #measurements, errors = measure(self.agile_inst)
        #for i, m in enumerate(measurements):
        #    print(f'Kanavasta {i} saatiin arvo {m:2f}')

    def on_quit_button_click(self):
        "Close the program after clicking Quit-button"
        self.logger.info('Suljetaan agilent-yhteys')
        close_agilent_connection(self.agile_inst)
        self.logger.info('Suljetaan sarjaportti-yhteys')
        self.serial.close()
        self.master.quit()

    def on_measure_button_click(self):
        """Set the stable flag to true for signal that humidity is stable for measurements"""
        self.stable = True
        self.measureButton.config(state='disabled')
        #self.master.after(2000, self.undisable_measurebutton)

    def undisable_measurebutton(self):
        self.measureButton.config(state='enabled')

    def on_ready_button_click(self):
        """Set the flag to be ready"""
        self.done = True

if __name__ == '__main__':
    print('Testataan tässä')

    """""
    from sensor import Sensor
    def create_data(n):
        tarr = np.arange(0, 2*n, 1) + 1
        humid = np.abs(tarr - np.median(tarr))

        humid_m = np.abs(humid - np.max(humid)) + (np.random.rand(2*n) - 0.5)
        reference = np.abs(humid - np.max(humid))

        return tarr, humid_m, reference


    settings = {'slope_threshold': 1,
                'intercept_threshold': 1,
                'regline_threshold': 1,
                'ref_threshold': 1,
                'hyst_threshold': 1}



    n = 100

    sensors = []
    for i in np.arange(3):
        testsensor = Sensor(i, i, 'r', settings)
        testsensor.timearr, testsensor.humidity, reference = create_data(n)
        testsensor.peaktime = n + 0.5

        testsensor.process_results(reference=reference)

        sensors.append(testsensor)


    fobject = open('/home/laitinea/Documents/Kalibrointisofta/tulosteen_testit/yhteenveto', 'w+')
    fobject.write('Yhteenveto anturien tuloksista\n\n')
    fobject.write('Anturi | Lineaarisuus | Hystereesis | Ref ero | Tulos\n')
    for sensor in sensors:
        print(sensor.get_sid())
        print(sensor.maxdiff_regline)
        print(sensor.hyst_max)
        print(sensor.maxdiff_ref)
        fobject.write(f'{sensor.get_sid():^7}|'
                      f'{sensor.maxdiff_regline:^14.2f}|'
                      f'{sensor.hyst_max:^13.2f}|'
                      f'{sensor.maxdiff_ref:^9.2f}|')
        #if sensor.test_passed:
        #    fobject.write(f'{"GO":^6}\n')
        #else:
        #    fobject.write(f'{"NOGO":^6}\n')
        fobject.write(f'{sensor.test_result}')

    """""

    import configparser
    from sensor import Sensor
    from logging_functions import make_logger

    # Get the calibration thresholds from the settings.init file
    config = configparser.ConfigParser()
    config.read('settings_test.init')
    sensor_settings = config['calibration_thresholds']
    calib_settings = config['calibration_settings']

    # Make a logger
    logger = make_logger('Testi', dir_suffix='Tulosteen_testit')


    from init_functions import init_settings
    # Get sensor data from file
    sensor_ids = ['R0721085', 'J3950045', 'J4060018', 'J3950070', 'J4060020', 'J0710026', 'M1350623', 'N1040646',
                  'J4060008', 'N1040650', 'N1040660', 'M1350601', 'N1040661', 'J0650036', 'R0721080']

    print(f'Antureita: {len(sensor_ids)}')

    sensor_files = os.listdir('/home/laitinea/Documents/Kalibrointisofta/esimerkkiajoja')
    sensors = {}

    for i, sid in enumerate(sensor_ids):

        with open(f'/home/laitinea/Documents/Kalibrointisofta/esimerkkiajoja/{sid}.DAT') as fobj:
            lines = fobj.readlines()
            ref = np.array([float(x.split()[0].replace(',', '.')) for x in lines[1:]])
            hum = np.array([float(x.split()[1].replace(',', '.')) for x in lines[1:]])
            temp = np.random.randint(len(ref))
            mtime = np.arange(len(ref))

        #sid = file.split('.')[0]
        s = Sensor(sid, i+1, 'crimson', sensor_settings, debug=True)
        s.timearr = mtime
        s.humidity = hum
        s.peaktime = mtime[np.argmax(ref)] + 0.01

        sensors[i] = s
    # Initialize the settings
    #settings = {'a': 0, 'b': 1, 'sensors': sensors}

    settings = {'a': 1, 'b': 0, 'sensors': sensors, 'agile_inst': None, 'lmode': True, 'serial': None,
                'sensortype': 'A', 'meastype': 'K'}
    settings.update(calib_settings)
    settings.update(config['DEFAULT'])
    settings.update(sensor_settings)
    settings['logger'] = logger

    save_folder = settings['savefold']
    if os.path.isdir(save_folder):
        settings['save_folder'] = save_folder

    settings['calibtype'] = 'A'


    ""
    a = float(settings['a'])
    b = float(settings['b'])
    sensors = settings['sensors']
    agile_inst = settings['agile_inst']
    lmode = settings['lmode']
    serial = settings['serial']
    save_folder = settings['save_folder']
    sensortype = settings['sensortype']
    meastype = settings['meastype']

    # TODO: Onko tämä paras tarkastelu (Jos tiedostoa ei löydy tai agilentiin ei yhteyttä -> suljetaanko suoraan?)


    # Launch the GUI and the software
    root = tk.Tk()
    root.title('Kalibrointisofta')
    app = CalibSoftware(root, settings)
    app.reference = ref
    app.mtime_reference = mtime
    root.mainloop()

    app.save_data()

    testpath = '../tulokset_esimerkki/yhteenveto_testi.txt'
    with open(testpath, 'w+') as fobj:

        fobj.write('Yhteenveto anturien tuloksista\n\n')
        fobj.write('Kanava |  Anturi  |   A  |  B   | R2  |  Hyst |  Lin |  Ero 1 |  Ero 2 | Koodi | Tulos\n')

        template = '{:>7}|{:^10}|{:5.1f} |{:4.3f} |{:5.3f}|{:+6.1f} |{:5.1f} |{:+7.1f} |{:+7.1f} |{:^7}|{:^6}\n'
        for i, sens in sensors.items():
            fobj.write(template.format(sens.channel,
                                       sens.sid,
                                       sens.intercept,
                                       sens.slope,
                                       sens.r2,
                                       sens.hyst_max,
                                       sens.maxdiff_regline,
                                       sens.maxdiff_ref_low,
                                       sens.maxdiff_ref_high,
                                       sens.code,
                                       sens.test_result))

    app.on_quit_button_click()