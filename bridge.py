import sys
sys.path.insert(0,'vendor')
import MetaTrader5 as m
path=r'C:\Program Files\MetaTrader 5\terminal64.exe'
if not m.initialize(path,timeout=6000):raise RuntimeError(m.last_error())
if __name__=='__main__':
 a=m.account_info();t=m.terminal_info()
 print(t.connected,t.trade_allowed,t.tradeapi_disabled)
 if a:print(a.company,a.trade_mode,a.margin_mode,a.currency,a.trade_allowed,len(m.positions_get() or []),[(s.name,s.visible,s.trade_mode,s.trade_exemode,s.filling_mode) for s in m.symbols_get() if 'XAUUSD' in s.name][:8])
 m.shutdown()
