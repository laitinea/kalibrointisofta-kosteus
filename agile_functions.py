# coding=utf-8

#import visa
import pyvisa as visa
import socket
import time
import numpy as np

"""
Connection to the agile is determined here
"""

def test_agilent(ip, chlist='(@1001:1020)'):
    "Take measurement from agilent. IP is the address of agilent"

    # Avataan resource manager python-backendilla (@py)
    rm = visa.ResourceManager('@py')

    if not test_connection(ip):
        print('Ei yhteyttä agilentiin')
        return 0

    # Haetaan IP:n avulla
    inst = rm.open_resource(f'TCPIP::{ip}::INSTR')
    # Haetaan nimen perusteella: Näyttää toimivan myös
    #inst = rm.open_resource('TCPIP0::A-34980A-00289::INSTR')

    # Query: haetaan IDN
    msg = inst.query('*IDN?')

    print(f'Laitteen id on {msg}')

    #print('Koetetaan hakea mittaus:')
    #meas = inst.write('MEASure?, (@2001)')
    #meas = inst.read_bytes(1)
    #print(f'Mittaus on {meas}')


    # Reset and clear
    print('Tyhjennetään ja alustetaan...')
    inst.write('*RST')
    inst.write('*CLS')

    print('Asetukset...')
    #chlist = '(@1001:1010)'
    # Configure channel 2001 to measure DCV
    #inst.write(f'CONFigure:VOLTage:DC 10, MAX, (@2001:2010)')
    inst.write(f'CONFigure:VOLTage:DC 1, 0.00003, {chlist}')

    # Autozero off
    inst.write(f'SENSe:VOLTage:DC:ZERO:AUTO OFF, {chlist}')

    # Delay to Zero
    #inst.write('ROUTe:CHANnel:DELay 0, (@2001:2010)')

    # Trigger delay to zero
    #inst.write('TRIGger:DELAY:AUTO OFF')
    #inst.write('TRIGger:DELAY 0')

    # Trigger 1000 times, measure once
    #inst.write('TRIGger:COUNt 10')
    #inst.write('SAMPLe:COUNt 1')

    # Scan list
    inst.write(f'ROUT:SCAN {chlist}')
    inst.write('SAMP:COUN 1')
    inst.write('ROUT:SCAN:ORD 0')

    inst.write('DISPlay:STATe OFF')
    inst.write('DISPlat:TEXT \'Measuring\'')

    print('Aloitetaan mittaus...')
    # Initiate and wait until done
    inst.write('INIT')
    print('Nukutaan 5s...')
    time.sleep(5)

    #print('Odotellaan että valmis...')
    #inst.write('*OPC?')

    #time.sleep(5)
    # Get reading

    print('Haetaan mittaus...')
    measurement = inst.query('FETCh?')
    print('Laittelta tullut data:')
    print(measurement)

    #inst.write('CONF:VOLT:DC 1,0.000003 (@1001:1010)')
    #time.sleep(10)
    #inst.write('ROUT:SCAN (@2001)')
    #time.sleep(10)
    #print(inst.read())
    #measurement = inst.query('DATA:LAST?')
    #measurement = inst.query('READ?')
    #measurement = inst.write('ROUT:SCAN (@2001)')
    #measurement = inst.write('FETc?')


    #print(measurement)
    mlist = measurement.split(',')
    print(f'Mittauspisteitä {len(mlist)} kpl')

    marray = np.array([float(x) for x in mlist])
    print(f'Keskiarvo: {marray.mean()}')
    print(f'Hajonta on: {marray.std()}')
    print(f'Mittaukset: {marray}')

    #measurement = int(measurement.split(r'\\')[0])

    #print(f'Mittausarvo: {measurement}')

    inst.close()

    return


def initialize_agilent(ip, chlist):
    'Initialize the connection to agilent at given ip address and the list of channels to configure'

    print('Alustetaan agilent...')
    # Open the resource manager
    rm = visa.ResourceManager('@py')

    # Connect to agilent: If the ip is default, try to connect with the instrument id
    if ip == 'default':
        inst = rm.open_resource('TCPIP0::A-34980A-00289::INSTR')
    else:
        inst = rm.open_resource(f'TCPIP::{ip}::INSTR')

    # Reset and clear
    inst.write('*RST')
    inst.write('*CLS')

    # Configure to DC measurement
    inst.write(f'CONFigure:VOLTage:DC 1, 0.00003, {chlist}')
    inst.write(f'CONFigure:VOLTage:DC 1, 0.00003, (@1001:1020)')

    # Autozero off
    inst.write(f'SENSe:VOLTage:DC:ZERO:AUTO OFF, {chlist}')
    inst.write(f'SENSe:VOLTage:DC:ZERO:AUTO OFF, (@1001:1020)')

    # List to scan
    if type(chlist) == str:
        inst.write(f'ROUT:SCAN {chlist}')
    elif type(chlist) == list:
        for channel in chlist:
            print(f'Lisätään kanava {channel} agilent listaan numerolla (@{1000+int(channel)})')
            inst.write(f'ROUT:SCAN:ADD (@{1000+int(channel)})')
            time.sleep(1)
    inst.write('SAMP:COUN 1')
    inst.write('ROUT:SCAN:ORD 0')

    # Turn display off
    inst.write('DISPlay:STATe OFF')

    # Write to disp
    inst.write('DISPlat:TEXT \'Mitataan\'')

    print('Alustus valmis')
    channels = inst.query('ROUTe:SCAN?')

    return inst


def measure(inst, n=10):
    'Take the measurement n times at each channel (scanning through channels n times)'

    # Initiate and wait until done
    #inst.write('INIT')
    #inst.write('*OPC?')

    marray = np.array([])
    for i in np.arange(0, n):

        # Initiate and wait until done
        inst.write('INIT')
        inst.write('*OPC?')

        # Fetch the measurement
        measurement = inst.query('FETCh?')

        # Arrange into a list
        mlist = measurement.split(',')

        try:
            marray = np.append(marray, np.array([float(x) for x in mlist]))
        except ValueError:
            inst.write('INIT')
            inst.write('*OPC?')

            # Fetch the measurement
            measurement = inst.query('FETCh?')
            mlist = measurement.split(',')
            marray = np.append(marray, np.array([float(x) for x in mlist]))

    # Count how many channels are measured
    channels_num = int(marray.size / n)

    # Initialize the arrays for measurements and errors for each channel
    measurements = np.array([])
    errors = np.array([])

    # Convert from voltage to RH: Multiply by 100!
    marray = 100*marray

    # For each channel, take the corresponding measurements and count the mean and std
    for i in np.arange(0, channels_num):
        channel_measurements = marray[i::channels_num]
        measurements = np.append(measurements, channel_measurements.mean())
        errors = np.append(errors, channel_measurements.std())

    # Return the measurements and errors for each channel
    return measurements, errors


def test_connection(ip):
    "Test the connection to agilent"
    rm = visa.ResourceManager('@py')

    try:
        if ip == 'default':
            inst = rm.open_resource('TCPIP0::A-34980A-00289::INSTR')
        else:
            inst = rm.open_resource(f'TCPIP::{ip}::INSTR')
	
        id = inst.query('*IDN?')
	
        return True

    except (ConnectionRefusedError, OSError, visa.errors.VisaIOError):
        return False

def close_agilent_connection(inst):

    inst.write('*RST')
    inst.before_close()
    inst.close()

if __name__ == '__main__':

    #measure('193.166.214.231')

    import sys

    args = sys.argv

    print(args)

    if args[-1] == '0':
        print('Vain testi, lopetetaan')
        print(f'Chlist: (@{args[2]})')
        sys.exit()

    agilent_ip = '192.168.3.253'
    #agilent_ip = args[1]
    chlist = f'(@{args[1]})'
    chlist = [int(x) for x in args[1].split(',')]
    print(f'Chlist is {chlist}')

    '(@1001:1010)'

    #testc = test_connection('193.166.214.231')
    #testc = test_connection(agilent_ip)
    #testc = test_connection('default')

    # Ja testataan mittaus-funktio

    if 'test_connection' in args:
        print('Testing the connection to agilent')
        test_connection(agilent_ip)

    if 'test_agilent' in args:
        print('Testing agilent')
        test_agilent(agilent_ip)

    if 'test_measure' in args:
        print('Testing measuring')
        inst = initialize_agilent(agilent_ip, chlist)
        measurements, errs = measure(inst)
        for ch, meas in zip(chlist, measurements):
            print(f'Kanavassa {ch} arvo {meas}')

    if 'test_continuous_meas' in args:
        print('Testing continuous measurements')
        n = 20
        inst = initialize_agilent(agilent_ip, chlist)
        for i in range(n):
            #measurements, errs = measure(inst)

            #inst.write('INIT')
            #inst.write('*OPC?')

            # Fetch the measurement
            #measurement = inst.query('FETCh?')

            # Arrange into a list
            #measurements = measurement.split(',')

            measurements, errs = measure(inst)
            for ch, meas in zip(chlist, measurements):
                print(f'Mittaus {i} / {n}')
                print(f'Kanavassa {ch} arvo {meas}')

            time.sleep(5)


    #if(testc):
    #    print('Agilent yhteys toimii!')

    #    print('Testataan')

    #    inst = initialize_agilent(agilent_ip, '(@1001:1001)')
        #inst = initialize_agilent('default', '(@1001:1015)')
    #    measurements, errors = measure(inst, n=3)

    #    inst.close()

    #    for i, (RH,err) in enumerate(zip(measurements,errors)):
    #        print(f'Channel {i+1}: {RH} +/- {err} %RH')
        #print(f'Measurements: {measurements}')
        #print(f'Errors: {errors}')
    #else:
    #    print('Ei yhteyttä agilentiin')
