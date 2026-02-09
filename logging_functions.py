import logging
import datetime
import os


def make_logger(fname, dir_suffix=None):

    if dir_suffix:
        dirname = f'logs{dir_suffix}'
    else:
        dirname = 'logs'

    if not os.path.isdir(f'../{dirname}'):
        os.mkdir(f'../{dirname}')

    datenow = datetime.datetime.now()

    if not os.path.isdir(f'../{dirname}/{datenow.strftime("%Y-%m-%d_%H-%M")}'):
        os.mkdir(f'../{dirname}/{datenow.strftime("%Y-%m-%d_%H-%M")}')

    fmt = '%(asctime)s %(name)s %(levelname)s: %(message)s'
    logging.basicConfig(filename=f'../{dirname}/{datenow.strftime("%Y-%m-%d_%H-%M")}/{fname}.log',
                        datefmt='%Y-%m-%d %H:%M:%S',
                        format=fmt)

    logger = logging.getLogger(f'{fname}')
    logger.setLevel(logging.INFO)

    return logger

if __name__ == '__main__':

    import time

    logger = make_logger('testi', dir_suffix='_test_folder')

    logger.info('Aloitetaan loggaus')

    print('Ensimmäinen sleep')
    time.sleep(5)

    logger.info('Jotain tapahtuu')

    print('Toinen sleep')
    time.sleep(5)

    logger.warning('Varoitus!!')

    msg = f'Tämä\n{26*" "}Kahdella rivillä'

    logger.info(msg)
    logging.shutdown()

    print('Valmis')