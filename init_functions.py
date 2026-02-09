# coding=utf-8

"""
Initialization functions for the program
"""
import logging_functions
from sensor import Sensor
from agile_functions import initialize_agilent, test_connection, measure
from moxa_functions import initialize_socket, test_moxa_connection
import serial
import configparser
import os
from get_reference_measurement import open_serial_connection

# Get the calibration thresholds from the settings.init file
config = configparser.ConfigParser()
config.read('settings.init')
sensor_settings = config['calibration_thresholds']
calib_settings = config['calibration_settings']
a = float(config['DEFAULT']['a'])
b = float(config['DEFAULT']['b'])
agilent_ip = config['DEFAULT']['agilent_ip']
sensors_max = int(config['DEFAULT']['smax'])
save_folder = config['DEFAULT']['savefold']
colors_list = ['red', 'blue', 'green', 'gray', 'goldenrod', 'violet', 'maroon',
               'saddlebrown', 'orange', 'lightseagreen', 'indigo', 'cadetblue',
               'indianred', 'slateblue', 'darkolivegreen', 'crimson', 'forestgreen',
               'steelblue', 'sienna', 'teal', 'purple']

def check_sensor_sids(sensors, sensors_amount, print_channels=True):

    if print_channels:
        for sensor in sensors.values():
            print(f'Kanava {sensor.get_channel()}: sarjanumero {sensor.get_sid()}')

        sensors_ok = input('Muutetaanko antureita? [k/e] ')
    else:
        sensors_ok = 'k'

    while sensors_ok.upper() != 'E':
        if sensors_ok.upper() != 'K':
            sensors_ok = input('Vastaa K (kyllä) tai E (ei): ')
        else:
            sid_invalid = True
            while sid_invalid:
                try:
                    print(f'Antureiden maksimimäärä: {sensors_max}')
                    sensor_to_update = int(input('Minkä kanavan sarjanumero muutetaan / mihin kanavaan lisätään?: '))

                    new_sid = input('Uusi sarjanumero (tyhjä poistaa kanavan anturin): ')
                    sid_invalid = False
                #except (ValueError, KeyError):
                #    print(f'Anna numero väliltä 1 - {sensors_amount}')

                    if new_sid in [x.get_sid() for x in sensors.values()]:
                        print('Sarjanumero jo käytössä, tarkista annettu sarjanumero')
                        continue
                    elif new_sid == '':
                        removed_sens = sensors.pop(sensor_to_update)
                        print(f'Poistettu anturi {removed_sens.get_sid()}')
                    elif sensor_to_update > sensors_max:
                        print(f'Anna kanava väliltä 1-{sensors_max}')
                    elif sensor_to_update not in sensors.keys():
                        print(f'Lisätty anturi {new_sid} kanavaan {sensor_to_update}')
                        sensors[sensor_to_update] = Sensor(new_sid, sensor_to_update, colors_list[sensor_to_update],
                                                           sensor_settings)
                    else:
                        sensors[sensor_to_update].update_sid(new_sid)
                        print(f'Anturin {sensor_to_update} uusi sarjanumero: {new_sid}')

                    print('Anturit:')
                    sensors = dict(sorted(sensors.items()))
                    for sensor in sensors.values():
                        print(f'Kanava {sensor.get_channel()}: {sensor.get_sid()}')
                    sensors_ok = input('Muutetaanko muita? [k/e] ')

                except (ValueError, KeyError):
                    print(f'Anna numero väliltä 1 - {sensors_amount}')

    return sensors

def get_settings_from_cmdline():
    "Get the initialization settings for the program from the command line"
    # Read the Vaisala correction factors a and b
    # a = input('Anna ensimmäinen korjauskerroin: ')
    # b = input('Anna toinen korjauskerroin: ')
    # print('')

    # Get the number of sensors under calibration; must be integer between
    # 1 and 20
    is_valid = False
    while (not is_valid):
        try:
            sensors_amount = int(input('Annan sensoreiden määrä: '))
            if (sensors_amount > sensors_max) | (sensors_amount < 1):
                print(f'Virheellinen antureiden määrä: anna numero välillä 1..{sensors_max}')
            else:
                is_valid = True
        except ValueError:
            print(f'Virheellinen antureiden määrä: anna numero välillä 1..{sensors_max}')

    # TODO: Jonkinlainen tarkistus että kaikki sarjanumerot oikein
    colors_list = ['red', 'blue', 'green', 'gray', 'goldenrod', 'violet', 'maroon',
                   'saddlebrown', 'orange', 'lightseagreen', 'indigo', 'cadetblue',
                   'indianred', 'slateblue', 'darkolivegreen']
    sensors = {}
    i = 0
    print(f'Syötä anturit: Anna ensin anturin kanava väliltä 1 - {sensors_max} ja sitten sarjanumero välilyönnillä erotettuna')
    #while (i < sensors_amount):
    for i in range(1, sensors_amount+1):
        sid_invalid = True
        while sid_invalid:
            input_string = input(f'Anna anturin {i} kanava ja sarjanumero: ')
            try:
                channel, sid = input_string.split()
            except ValueError:
                print('Syötä sekä kanava että sarjanumero välilyönnillä erotettuna')
                continue
            try:
                channel = int(channel)
            except ValueError:
                print(f'Anna kanava väliltä 1 - {sensors_max}')
                continue
            if channel not in range(1,sensors_max+1):
                print(f'Anna kanava väliltä 1 - {sensors_max}')
                continue
            #sid = input(f'Anna kanavan anturin sarjanumero: ')
            # if(sid in sensors.keys()):
            if sid in [x.get_sid() for x in sensors.values()]:
                print('Sarjanumero jo annettu, tarkista annettu sarjanumero')
                continue
            elif int(channel) in [x.get_channel() for x in sensors.values()]:
                print(f'Kanava jo käytössä!')
                continue
            else:
                sid_invalid = False
        #sensors[i + 1] = Sensor(sid, i + 1, colors_list[i], config['calibration_thresholds'])
        sensors[channel] = Sensor(sid, channel, colors_list[i], config['calibration_thresholds'])
        #i = i + 1

    print('')
    # Check that the sensors are all ok:
    #for sensor in sensors.values():
    #    print(f'Kanava {sensor.get_channel()}: sarjanumero {sensor.get_sid()}')

    sensors = check_sensor_sids(sensors, sensors_amount)

    #sensors_ok = input('Sensoreiden sarjanumerot ok? [k/e] ')

    #while sensors_ok.upper() != 'K':
    #    if sensors_ok.upper() != 'E':
    #        sensors_ok = input('Vastaa K (kyllä) tai E (ei): ')
    #    else:
    #        sid_invalid = True
    #        while sid_invalid:
    #            try:
    #                sensor_to_update = int(input('Minkä kanavan sarjanumero muutetaan?: '))
    #                new_sid = input('Uusi sarjanumero: ')
    #                sid_invalid = False
    #            except (ValueError, KeyError):
    #                print(f'Anna numero väliltä 1 - {sensors_amount}')

    #            if new_sid in [x.get_sid() for x in sensors.values()]:
    #                print('Sarjanumero jo käytössä, tarkista annettu sarjanumero')
    #            else:
    #                sensors[sensor_to_update].update_sid(new_sid)
    #                print(f'Anturin {sensor_to_update} uusi sarjanumero: {new_sid}')
    #                sensors_ok = input('Sensoreiden sarjanumerot ok? [k/e] ')

    return {'a': a, 'b': b, 'sensors': sensors}


def get_settings_from_file():
    """Get the initialization settings from a file"""

    sensors_notok = True

    #while sensors_notok:
    path = input('Anna tiedoston nimi (s sulkee ohjelman): ')

    if path == '':
        path = '../Anturit/init.txt'

    elif path.upper() == 'S':
        return 0

    try:
        f = open(f'../Anturit/{path}', 'r')
    except FileNotFoundError:
        print(f'Tiedostoa {path} ei löydy')
        return 0
        #continue

    print(f'Luetaan anturit tiedostosta {path}\n')

    # Open the file
    # try:
    #    f = open('init.txt','r')
    # except FileNotFoundError:
    #    print('Init tiedostoa ei löydy')
    #    return 0

    sensors = {}
    colors_list = ['red', 'blue', 'green', 'gray', 'goldenrod', 'violet', 'maroon',
                   'saddlebrown', 'orange', 'lightseagreen', 'indigo', 'cadetblue',
                   'indianred', 'slateblue', 'darkolivegreen', 'crimson']

    lines = f.readlines()
    for i, line in enumerate(lines):
        try:
            channel = int(line.split('.')[0])
        except IndexError:
            print('Tiedoston muoto virheellinen!')
            return 0
        try:
            sid = line.split(':')[1].strip()
        except IndexError:
            continue

        if sid != '':
            #sensors[i + 1] = Sensor(line.split(':')[1].strip(), i + 1, colors_list[i],
            #                        config['calibration_thresholds'])
            sensors[channel] = Sensor(line.split(':')[1].strip(), channel, colors_list[i],
                                    sensor_settings)

        # Tarkistetaan että sensorit luettu oikein
        #print('Kalibroitavat anturit: ')
        #for sensor in sensors.values():
        #    print(f'\t {sensor.get_sid()}')

    sensors = check_sensor_sids(sensors, len(sensors.keys()))
        #sensorit_ok = input('Haluatko muuttaa? (s sulkee ohjelman) [k/e] ')
        #while not (sensorit_ok.lower() in ['kyllä', 'k', 'ei', 'e', 's', 'sulje']):
        #    sensorit_ok = input('Vastaa [k]yllä tai [e]i [k/e]')

        #if sensorit_ok.lower() in ['kyllä', 'k']:
        #    sensors_notok = True
        #elif sensorit_ok.lower() in ['ei', 'e']:
        #    sensors_notok = False
        #elif sensorit_ok.lower() in ['s', 'sulje']:
        #    return 0

    return {'a': a, 'b': b, 'sensors': sensors}


def get_digital_sensors():
    print('\nHaetaan sensoreiden tiedot...')
    sensors = {}
    colors_list = ['red', 'blue', 'green', 'gray', 'goldenrod', 'violet', 'maroon',
                   'saddlebrown', 'orange', 'lightseagreen', 'indigo', 'cadetblue',
                   'indianred', 'slateblue', 'darkolivegreen', 'crimson']

    for port in range(1, 17):
        print(f'\r\tPortti {port}/16', end='')
        sock = initialize_socket(port)
        if sock:
            sensors[port] = Sensor(sock[1], port, colors_list[port - 1], config['calibration_thresholds'], s=sock[0])
    print('')
    for port, sensor in sensors.items():
        print(f'Sensori {sensor.get_sid()} portissa {port}')

    return {'a': a, 'b': b, 'sensors': sensors}


def init_settings(logger, lmode=False, ref_sensor=True):
    """Alustetaan asetukset"""

    logger.info('Alustetaan asetukset')

    # Test the connection to agilent at first:
    # if(not test_connection('default') and (not lmode)):
    #    print('Ei yhteyttä agilentiin: tarkasta että laite on päällä ja verkko oikea')
    #    return 0
    
    logger.info(f'Lmode on {lmode}')
    # Test the connection to reference sensor:
    if (not lmode) and ref_sensor:
        logger.info('Avataan yhteys ttyS0-porttiin')
        ser = open_serial_connection('/dev/ttyS0')
    elif (not lmode) and (not ref_sensor):
        ser = 'Skipattu'
    else:
        ser = serial.Serial('/home/laitinea/serial-port-sim')
    if (not ser) and (not lmode):
        return 0

    # Ask the for sensor type
    #sensortype = input('Kalibroidaanko digitaalisia vai analogisia antureita? [d/a]: ')
    #while sensortype.upper() not in ['D', 'A']:
    #    if sensortype == '':
    #        return 0
    #    else:
    #        sensortype = input('Vastaa joko d [digitaalinen] tai a [analoginen]: ')

    sensortype = 'A'

    #calibtype = input('Alku- vai loppukalibrointi? [a/l]: ')
    #while not calibtype.upper() in ['A', 'L', 'ALKU', 'LOPPU']:
    #    if calibtype == '':
    #        return 0
    #    else:
    #        calibtype = input('Vastaa a [alku] tai l [loppu]: ')

    calibtype = 'A'

    # Test the connection to agilent at first:

    if sensortype.upper() == 'A':
        meastype = 'K'
        if not test_connection(agilent_ip) and (not lmode):
            print('Ei yhteyttä agilentiin: tarkasta että laite on päällä ja verkko oikea')
            return 0
    else:
        meastype = input('Kalibroidaanko lämpötilaa vai kosteutta? [l/k]: ')
        while not meastype.upper() in ['L', 'K', 'LÄMPÖTILA', 'KOSTEUS']:
            if meastype == '':
                return 0
            else:
                meastype = input('Vastaa l [lämpötila] tai k [kosteus]: ')

        # calibtype = input('Alku- vai loppukalibrointi? [a/l]: ')
        # while (not calibtype.upper() in ['A', 'L', 'ALKU', 'LOPPU']):
        #    if (calibtype == ''):
        #        return 0
        #    else:
        #        calibtype = input('Vastaa a [alku] tai l [loppu]: ')

        if not test_moxa_connection() and (not lmode):
            return 0

    if sensortype.upper() == 'A':
        from_where = input('Luetaanko sensorit tiedostosta vai komentoriviltä? [t/k]: ')
        while True:
            if from_where.upper() == 'T':
                settings = get_settings_from_file()
                if not settings:
                    return 0
                break
            elif from_where.upper() == 'K':
                settings = get_settings_from_cmdline()
                break
            else:
                from_where = input('Vastaa joko t [tiedostosta] tai k [komentoriviltä]: ')
    else:
        if(lmode):
            settings = get_settings_from_file()
        else:
            settings = get_digital_sensors()

    # Set the sensortype in settings
    settings['sensortype'] = sensortype.upper()
    settings['meastype'] = meastype.upper()[0]
    settings['calibtype'] = calibtype.upper()[0]

    # Assign the save folder
    if os.path.isdir(save_folder):
        settings['save_folder'] = save_folder
    else:
        print(f'Kansiota {save_folder} ei löydy: tarkista settings.init!')
        return 0

    # Ask the user if the calibration is ready to begin
    # ready = 'e'
    # while ready.lower() in ['e', 'ei']:
    #    ready = input('Onko kalibrointi valmis alkamaan? [k/e]: ')
    #    if (ready == ''):
    #        return 0

    # Initialize the agilent or moxa
    sensors_num = len(settings['sensors'].values())
    chlist = f'(@1001:{1000 + sensors_num})'
    chlist = list(settings['sensors'].keys())
    if lmode:
        print('Using local mode, skipping agile connection...')
        settings['agile_inst'] = 'agile'
        # settings['serial'] = serial.Serial('/home/laitinea/serial-port-sim')
    else:
        inst = initialize_agilent(agilent_ip, chlist)
        measurements, errs = measure(inst)

        for channel, meas in zip(chlist, measurements):
            print(f'Kanavan {channel} anturin arvo: {meas:.1f}')

        sensors_notok = True
        while sensors_notok:
            change_sensors = input('Muutetaanko tai poistetaanko antureita? [k/e] ')
            if change_sensors.lower() in ['k', 'kyllä']:
                settings['sensors'] = check_sensor_sids(settings['sensors'], sensors_num, print_channels=False)
                chlist = list(settings['sensors'].keys())
                if lmode:
                    print('Using local mode, skipping agile connection...')
                    settings['agile_inst'] = 'agile'
                    # settings['serial'] = serial.Serial('/home/laitinea/serial-port-sim')
                else:
                    measurements, errs = measure(inst)

                for channel, meas in zip(chlist, measurements):
                    print(f'Kanavan {channel} anturin arvo: {meas:.1f}')
                #sensors_notok = False
            elif change_sensors.lower() not in ['e', 'ei']:
                print('Vastaa [k]yllä tai [e]i')
            else:
                sensors_notok = False

        settings['agile_inst'] = inst
        # TODO: Tähän tulee sarjaportin portti

    settings['serial'] = ser
    settings['lmode'] = lmode
    settings['logger'] = logger

    # Return the settings updated with the calibration settings from the settings file
    settings.update(calib_settings)

    logger.info('Asetukset valmiit')
    return settings


if __name__ == '__main__':
    # settings = get_settings_from_cmdline()
    # settings = get_settings_from_file()
    # print(settings)

    import sys

    logger = logging_functions.make_logger('init_test_logger')

    lmode = False
    ref_sensor = True
    if 'skip-ref' in sys.argv:
        print('Skipataan ref-anturi')
        ref_sensor = False
    if 'lmode' in sys.argv:
        print('Lmode aktivoitu')
        lmode = True

    settings = init_settings(logger, lmode, ref_sensor=ref_sensor)

    print(settings)

    #sensors = settings['sensors']

    #check_sensor_sids(sensors, len(sensors.values()))
