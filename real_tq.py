#!/usr/bin/env python
#  -*- coding: utf-8 -*-
__author__ = ''

import time
from datetime import datetime
import pandas as pd
import argparse

import common
import common.kline as kl
import common.log as log
from common.cell import get_cell, get_cell_info, get_cell_broker
from exchange.exchange_factory import get_exchange_names, create_exchange
from engine.quote.exchange import ExchangeQuoteEngine
from engine.trade.exchange import ExchangeTradeEngine
from db.mongodb import get_mongodb
import setup



def sycn_order_to_bill(cell_id, trader, trade_engine, order):
    if not order:
        return None
    if not trader.check_status_is_close(order):
        return order

    if trader.get_order_exec_qty(order) > 0:
        trades = [trade for trade in order.trade_records.values()]
        if len(trades) == 0:
            log.info('not trades! close order: {}'.format(order))
            return order
    else:
        trades = []

    trade_engine.sync_bill(trader, order, trades)
    trade_engine.get_position(cell_id)
    return None


def check_alive_orders(cell_id, trader, trade_engine, orders):
    if not orders:
        return []

    alive_orders = []
    for order in orders:
        if sycn_order_to_bill(cell_id, trader, trade_engine, order):
            alive_orders.append(order)
    return alive_orders


def create_orders(strategy, signal, cell_id, trader, rmk):
    orders = strategy.new_signal(signal)
    log.info('-----> {} orders: {}'.format(rmk, orders))
    orders = check_alive_orders(cell_id, trader, strategy.trade_engine, orders)
    return orders


def check_run_time(now_time):
    if now_time.weekday() in [5, 6]:
        return

    if 15 <= now_time.hour < 20:
        return False
    if 20 == now_time.hour and now_time.minute < 30:
        return False

    if 3 <= now_time.hour < 8:
        return False
    if 8 == now_time.hour and now_time.minute < 30:
        return False

    return True


def get_book_info(quote):
    return 'local time: {}    exchange time: {};    book:  {:6.1f}({:4d})  {:6.1f}({:4d})    {:6.1f}    {:6.1f}({:4d})  {:6.1f}({:4d})'.format(
                datetime.now(), quote.datetime, quote.bid_price2, quote.bid_volume2, quote.bid_price1, quote.bid_volume1,
                quote.last_price, quote.ask_price1, quote.ask_volume1, quote.ask_price2, quote.ask_volume2)


def update_super_df(exchange, super_df, sub_df):
    last_super_k = super_df.iloc[-1]

    new_super_open_time = sub_df[exchange.kline_key_open_time].iloc[0]
    new_super_k = {
        exchange.kline_key_open_time: new_super_open_time,
        exchange.kline_key_open:  sub_df[exchange.kline_key_open].iloc[0],
        exchange.kline_key_high:  sub_df[exchange.kline_key_high].max(),
        exchange.kline_key_low:   sub_df[exchange.kline_key_low].min(),
        exchange.kline_key_close: sub_df[exchange.kline_key_close].iloc[-1],
        exchange.kline_key_volume: sub_df[exchange.kline_key_volume].sum(),

        'open_oi':  sub_df['open_oi'].iloc[0],
        'close_oi': sub_df['close_oi'].iloc[-1],

        'id':       last_super_k['id'] + 1,
        'symbol':   last_super_k['symbol'],
        'duration': last_super_k['duration']
    }

    if 'open_time_dt'in last_super_k:
        new_super_k['open_time_dt'] = exchange.get_time_from_data_ts(new_super_open_time)

    new_super_k = pd.DataFrame(new_super_k, index=[0])
    return pd.concat([super_df, new_super_k], ignore_index=True)


def tq_loop(strategy, cell_id):
    exchange = strategy.trade_engine.get_cell_trader(cell_id)

    now_time = datetime.now()
    if not check_run_time(now_time):
        #print('{} not run time!'.format(now_time))
        return

    log.info('{}  {}  tq connect start!'.format(now_time, cell_id))
    api = exchange.connect()

    strategy.open_day(now_time)
    symbol = strategy.symbol
    dfs = []
    interval_secs = []
    interval_timedeltas = []
    for interval in strategy.intervals:
        interval_timedelta = kl.get_interval_timedelta(interval)
        interval_sec = int(interval_timedelta.total_seconds())
        log.info('{}  {}'.format(symbol, interval_sec))

        df = api.get_kline_serial(symbol, interval_sec, data_length=strategy.window)
        log.info(df)
        dfs.append(df)
        interval_secs.append(interval_sec)
        interval_timedeltas.append(interval_timedelta)

        strategy.set_ts_live(interval)
        strategy.ts_live[interval].update(df)

    trade_engine = strategy.trade_engine
    log.info('cell_id: {},  pst: {}'.format(cell_id, trade_engine.get_position(cell_id)))

    account = api.get_account()
    log.info(account)

    quote = api.get_quote(symbol)

    key_open_time = exchange.kline_key_open_time
    trader = exchange
    close_orders = []
    open_orders  = []
    sl_orders    = []
    open_signal = None
    sl_signal   = None
    cancel_time = None
    sub_df = dfs[0]
    cur_sub_open_time = exchange.get_time_from_data_ts(sub_df[key_open_time].iloc[-1])
    handle_open_time = None
    while True:
        '''
        api.wait_update()
        '''
        is_update = api.wait_update(deadline=time.time() + 60)

        now_time = datetime.now()
        if not check_run_time(now_time):
            log.info(f'{quote.datetime} {now_time}  tq connect stop!')
            break

        if not is_update:
            # print('{}  not update'.format(now_time))
            continue

        if api.is_changing(quote, "last_price"):
            log.info(get_book_info(quote))

        close_orders = check_alive_orders(cell_id, trader, trade_engine, close_orders)
        if not close_orders:
            if open_signal:
                log.info(get_book_info(quote))
                open_orders = create_orders(strategy, open_signal, cell_id, trader, 'delay open')
                open_signal = None
                continue
            elif sl_signal:
                log.info(get_book_info(quote))
                sl_orders = create_orders(strategy, sl_signal, cell_id, trader, 'delay stoploss')
                sl_signal = None
                continue

        open_orders = check_alive_orders(cell_id, trader, trade_engine, open_orders)
        sl_orders   = check_alive_orders(cell_id, trader, trade_engine, sl_orders)

        cur_sec = (now_time - cur_sub_open_time).total_seconds()
        if cur_sec > interval_secs[0] * 0.8 and (not cancel_time or (now_time - cancel_time).total_seconds() > 10):
            cancel_time = now_time
            cancel_bill_num = strategy.cancel_open_bills(cell_id)
            if cancel_bill_num > 0:
                log.info('{} cell_id: {},  cancel_bill_num: {}'.format(
                    now_time, cell_id, cancel_bill_num))

        diff_sec = interval_secs[0] - cur_sec
        if diff_sec <= 1 and ( not handle_open_time or handle_open_time < cur_sub_open_time):
            log.info(get_book_info(quote))
            log.info(f'pre 1 sec for calc k')
            handle_open_time = cur_sub_open_time

        for interval, df in zip(strategy.intervals[1:], dfs[1:]):
            if not api.is_changing(df.iloc[-1], key_open_time):
                continue
            df['open_time_dt'] = df[key_open_time].apply(exchange.get_time_from_data_ts)
            pre_k = df.iloc[-2]
            cur_k = df.iloc[-1]
            log.info("\n{} {} {}  {}  new kline id: {}, open time: {};  close  pre: {}  cur: {}".format(
                '-'*30, now_time, '-'*30, interval, cur_k.id, cur_k.open_time_dt, pre_k.close, cur_k.close))
            #log.info(df)

        if api.is_changing(sub_df.iloc[-1], key_open_time):
            sub_df['open_time_dt'] = sub_df[key_open_time].apply(exchange.get_time_from_data_ts)
            pre_k = sub_df.iloc[-2]
            cur_k = sub_df.iloc[-1]
            cur_sub_open_time = cur_k.open_time_dt
            log.info("\n{} {} {}  new kline id: {}, open time: {};  close  pre: {}  cur: {}".format(
                '-'*30, now_time, '-'*30, cur_k.id, cur_sub_open_time, pre_k.close, cur_k.close))
            if (cur_sub_open_time - pre_k.open_time_dt).total_seconds() > interval_secs[0]:
                continue
            #log.info(sub_df)

            new_sub_df = sub_df[:-1].copy()
            new_dfs = [new_sub_df]
            for interval_timedelta, df in zip(interval_timedeltas[1:], dfs[1:]):
                new_super_df = df[:-1].copy()
                cur_super_open_time = exchange.get_time_from_data_ts(df[key_open_time].iloc[-1])
                if cur_sub_open_time  == cur_super_open_time + interval_timedelta:
                    num = int(interval_timedelta / interval_timedeltas[0])
                    new_super_df = update_super_df(exchange, new_super_df, new_sub_df[-num:])
                    log.info(new_super_df)
                new_dfs.append(new_super_df)
            log.info(f'after handdle dfs.   :  {datetime.now()}')

            kdf = strategy.handle_feature(new_dfs)
            log.info(f'after handdle feature:  {datetime.now()}')
            kdf = strategy.predict(kdf)
            log.info(f'after predict        :  {datetime.now()}')
            #log.info(kdf)

            log.info(' {}   {}  cell id: {}  {}'.format(datetime.now(), '*'*20, cell_id, '*'*20))
            log.info(account)

            close_signal, open_signal, sl_signal = strategy.creat_cell_signals(kdf.iloc[-1], cell_id)
            log.info('-----> close_signal: {}'.format(close_signal))
            log.info('----->  open_signal: {}'.format(open_signal))
            log.info('----->    sl_signal: {}'.format(sl_signal))

            if close_orders or open_orders or sl_orders:
                log.info('-----> alive close_orders: {}'.format(close_orders))
                log.info('-----> alive  open_orders: {}'.format(open_orders))
                log.info('-----> alive    sl_orders: {}'.format(sl_orders))
                continue

            if close_signal:
                log.info(get_book_info(quote))
                close_orders = create_orders(strategy, close_signal, cell_id, trader, 'new close')

            if not close_orders:
                if open_signal:
                    log.info(get_book_info(quote))
                    open_orders = create_orders(strategy, open_signal, cell_id, trader, 'new open')
                    open_signal = None
                elif sl_signal:
                    log.info(get_book_info(quote))
                    sl_orders = create_orders(strategy, sl_signal, cell_id, trader, 'new stoploss')
                    sl_signal = None
            finish_time = datetime.now()
            log.info(f'-----> k handle ok!  cost: {finish_time-now_time}  local time: {finish_time}')
    exchange.close()


def tq_run():
    parser = argparse.ArgumentParser(description='real tq')
    parser.add_argument('-iid', required=True, help='cell id')
    parser.add_argument('-debug', action="store_true", help='run debug')
    parser.add_argument('--log', action="store_true", help='log info')
    parser.add_argument('--print', action="store_true", help='print info')
    args = parser.parse_args()

    cell_id = args.iid
    cell = get_cell(cell_id)
    exchange_name = cell['exchange']
    config_path   = cell["config_path"]

    config = common.get_json_config(config_path)
    module_name = config["module_name"].replace("/", ".")
    class_name = config["class_name"]

    if args.print:
        log.print_switch = True
    if args.log:
        log.log_switch = True
        logfilename = cell_id + ".log"
        log.init('real', logfilename)

    print(cell)
    cell_cluster = cell['cluster']
    cell_cluster_name  = cell_cluster[0]
    cell_cluster_model = cell_cluster[1]
    log.info(f'cell_cluster: {cell_cluster}')

    model_palams = config['cluster'][cell_cluster_name][cell_cluster_model]
    log.info(model_palams)
    threshold = cell['threshold']
    if threshold not in model_palams['selected_thresholds']:
        log.warning('threshold not in config')
        exit(1)

    broker_path, broker = get_cell_broker(cell)
    exchange = create_exchange(exchange_name, broker)
    if not exchange:
        log.info("exchange name: {} error!".format(exchange_name))
        exit(1)
    quote_engine = ExchangeQuoteEngine(exchange)
    trade_engine = ExchangeTradeEngine(config)
    trade_engine.commission_rate = cell['commission']['rate']
    trade_engine.set_cell(cell_id, exchange, *get_cell_info(cell))
    strategy = common.createInstance(module_name, class_name, config, quote_engine, trade_engine)
    strategy.set_y_threshold(cell_id, threshold)
    log.info(f'slippage: {trade_engine.slippage}, min_price_change: {trade_engine.min_price_change}')

    strategy.set_cluster(cell_cluster_name, cell_cluster_model)

    if hasattr(strategy, 'trainning'):
        strategy.trainning()

    pd.set_option('display.max_rows', None)
    pd.set_option('display.max_columns', None)
    pd.set_option('display.width', 1000)
    pd.set_option('display.float_format', None)
    #pd.set_option('display.float_format', lambda x: '%.6f' % x)
    #pd.options.display.float_format = None
    #pd.reset_option('display.float_format')

    while True:

        if args.debug:
            tq_loop(strategy, cell_id)
        else:
            try:
                tq_loop(strategy, cell_id)
            except Exception as ept:
                log.critical(ept)
        time.sleep(60)

