# coding=utf-8
import time

#import visa
import serial
from time import sleep
import numpy as np
import sys
import configparser

# Get the calibration point and temperatures for the reference sensor
config = configparser.ConfigParser()
config.read('reference_corrections.init')
temp_calib = [float(x) for x in config['DEFAULT']['lämpötila'].split(',')]
temp_correction = [float(x) for x in config['DEFAULT']['korjaus_lämpötila'].split(',')]
dewpoint_calib = [float(x) for x in config['DEFAULT']['kastepiste'].split(',')]
dewpoint_correction = [float(x) for x in config['DEFAULT']['korjaus_kastepiste'].split(',')]

"""
Here the function to get the measurement from the reference measurement is
determined
"""


def apply_correction(x, measured, correction):
    "Apply correction to x"

    if x < measured[0]:
        return x + correction[0]
    elif x > measured[-1]:
        return x + correction[-1]

    # Find the index for the measured temp where the quantity is higher than x
    ind = [i for i in range(len(measured)) if measured[i] > x][0]

    # Then do a linear fit for the correction
    corr = (x - measured[ind-1]) / (measured[ind] - measured[ind - 1]) * (correction[ind] - correction[ind - 1]) + correction[ind]

    return x + corr


def readlineCR(ser):
    rv = b""
    while True:
        ch = ser.read(2)
        rv += ch
        #print(f'Ch is {ch}')
        if ch == b'\n' or ch == b'' or ch == b'\r':
            return rv


def get_reference_measurement_lmode(serial_obj):

    "When using in lmode, use different way to get the data. For testing purposes only"

    serial_obj.flushInput()
    RH = 100*float(serial_obj.readline().split(b'\n')[0])
    temp = np.random.rand()

    return RH, temp


def get_reference_measurement(serial_obj, which='K'):
    "Get the measurement from the reference sensor"

    #print('Kirjoitetaan Tx sarjaportille')
    serial_obj.write(b'Tx?\r')
    #temp = float(readlineCR(serial_obj).decode("utf-8"))
    temp = float(serial_obj.readline().decode("utf-8"))
    temp = apply_correction(temp, temp_calib, temp_correction)
    #print(f'Temp on {temp}')

    if(which == 'K'):
        serial_obj.write(b'DP?\r')
        #dewpoint = float(readlineCR(serial_obj).decode("utf-8"))
        dewpoint = float(serial_obj.readline().decode("utf-8"))

        # Apply corrections
        dewpoint = apply_correction(dewpoint, dewpoint_calib, dewpoint_correction)

        #print(f'Korjattu temp on {temp}')


        # The pressure used for conversion of dew point and temperature to RH
        pressure = 950

        "TODO: RH kastepisteestä ja lämpötilasta; lämpötilan ja kosteuden korjaus!"
        # Saturation vapor pressure for temp and pressure
        #def Ew(temperature):
        #   return (1.0016+3.15*10**(-6)*pressure-(0.074/pressure))*6.112*np.exp((17.62*temp/(243.12+temp)))

        # Relative humidity from dew point and temperature
        RH = 100*np.exp(17.62*(dewpoint/(243.12 + dewpoint) - temp / (243.12 + temp)))

    else:
        RH = np.nan

    #measurement = ''
    #while ser.inWaiting()>0:
    #    print(f' Ser read on {ser.read()}')
    #measurement = serial_obj.readline()
    #print(f'Temp is {temp}')
    #print(f'Dew point is {dewpoint}')

    #RH = temp/dewpoint
    #serial_obj.flushInput()
    #measurement = 100*float(serial_obj.readline().split(b'\n')[0])
    # Nyt vain jotain randomia...
    #measurement = np.random.rand()
    return RH, temp


def open_serial_connection(address):

    # First try the port opens
    #try:
    #    ser = serial.Serial(port=serial_address,baudrate=9600,parity='N',bytesize=8, stopbits=1,timeout=0.7,xonxoff=0,rtscts=0)
    #except SerialException:
    #    print(f'Ei yhteyttä porttiin {address}')
    #    return 0

    ser = serial.Serial(port=address,
                        baudrate=9600,
                        parity='N',
                        bytesize=8,
                        stopbits=1,
                        timeout=0.7,
                        xonxoff=0,
                        rtscts=0)

    # Then check there is valid data coming
    try:
        ser.write(b'Tx?\r')
        temp = float(ser.readline().decode("utf-8"))

        ser.write(b'DP?\r')
        #dewpoint = float(readlineCR(serial_obj).decode("utf-8"))
        dewpoint = float(ser.readline().decode("utf-8"))

    except ValueError:
        print('Ei dataa vertailuanturilta, tarkista yhteys')
        return 0

    return ser


if __name__ == '__main__':

    " Testaukseen"

    if(len(sys.argv) < 1):
        print('Anna sarjaportin osoite!')
        exit()

    serial_address = sys.argv[1]
    print('Tehdään serial objekti')
    ser = open_serial_connection(serial_address)

    if ser:
        print('Yhteys toimi, haetaan dataa!')

        for i in range(1, 10):
            hum, temp = get_reference_measurement(ser)
            print(f'Saatu mittaus numero {i}: Lämpötila {temp:.2f} °C, kosteus: {hum:.2f} %RH')
            time.sleep(0.5)

    ser.close()


    #ser = serial.Serial(serial_address, timeout=0.7,xonxoff=0,rtscts=0)
    #ser = serial.Serial(port=serial_address,
    #                    baudrate=9600,
    #                    parity='N',
    #                    bytesize=8,
    #                    stopbits=1,
    #                    timeout=0.7,
    #                    xonxoff=0,
    #                    rtscts=0)


    #i = 0
    #while (i < 2):

     #   print('Kutsutaan mittausfunktio')
        #refm = get_reference_measurement(ser)
      #  refm = get_reference_measurement_lmode(ser)

       # print(f'\rCurrent reference measurement is {refm}',end='')

        #i += 1

        #sleep(1)
