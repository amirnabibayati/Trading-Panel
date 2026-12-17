#property strict
#property version "1.11"
#property description "Trading Panel | attach once on the selected XAUUSD hedging chart"
input bool AllowRealAccount=false;
const ulong Magic=521610;
string dir,session,server;
long login;
int mutex=INVALID_HANDLE;
bool fault=false,dirty=true;
ulong beat=0,lastEntry=0,lastMove=0;
struct Leg {
   string group;
   int index,side,stage,method,mins;
   long id,opened,seq;
   double entry,initial,target,volume,sl,tp,first,second,release,gap,step,lock,be,locked;
   bool automatic,trail,finalLeg,manual,closed,exitArmed,exitSent;
};
Leg legs[];

string N(double x){return DoubleToString(x,8);}
string B(bool x){return x?"1":"0";}
long I(string x){return StringToInteger(x);}
double D(string x){return StringToDouble(x);}
double P(double x){return NormalizeDouble(x,_Digits);}
bool positive(double x){return MathIsValidNumber(x) && x>0 && x<1e9;}
bool validAccount(){
   return login==AccountInfoInteger(ACCOUNT_LOGIN) && server==AccountInfoString(ACCOUNT_SERVER)
      && AccountInfoString(ACCOUNT_CURRENCY)=="USD"
      && AccountInfoInteger(ACCOUNT_MARGIN_MODE)==ACCOUNT_MARGIN_MODE_RETAIL_HEDGING
      && (AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO ||
         (AllowRealAccount && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_REAL));
}
bool ready(){
   return !fault && validAccount() && TerminalInfoInteger(TERMINAL_CONNECTED)
      && TerminalInfoInteger(TERMINAL_TRADE_ALLOWED) && MQLInfoInteger(MQL_TRADE_ALLOWED)
      && AccountInfoInteger(ACCOUNT_TRADE_ALLOWED) && AccountInfoInteger(ACCOUNT_TRADE_EXPERT);
}
bool publish(string name,string line){
   string tmp=dir+name+".tmp";
   int f=FileOpen(tmp,FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE)return false;
   bool ok=FileWriteString(f,line)>0;
   FileClose(f);
   return ok && FileMove(tmp,0,dir+name,FILE_REWRITE);
}
int find(long id){
   for(int i=ArraySize(legs)-1;i>=0;i--)if(legs[i].id==id)return i;
   return -1;
}
bool record(Leg &a,string kind){
   string s=kind+"|"+(string)TimeCurrent()+"|"+(string)a.id+"|"+a.group+"|"+(string)a.index+"|"+B(a.side==1)
      +"|"+(string)a.opened+"|"+N(a.entry)+"|"+N(a.initial)+"|"+N(a.target)+"|"+N(a.volume)
      +"|"+N(a.sl)+"|"+N(a.tp)+"|"+B(a.automatic)+"|"+B(a.trail)+"|"+(string)a.stage
      +"|"+N(a.first)+"|"+N(a.second)+"|"+B(a.finalLeg)+"|"+N(a.release)+"|"+(string)a.method
      +"|"+N(a.gap)+"|"+N(a.step)+"|"+N(a.lock)+"|"+N(a.exitArmed?-a.be:a.be)+"|"+(string)a.mins
      +"|"+B(a.manual)+"|"+N(a.locked)+"|"+B(a.closed)+"\r\n";
   int f=INVALID_HANDLE;
   for(int attempt=0;attempt<5;attempt++){
      f=FileOpen(dir+"events",FILE_READ|FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
      if(f!=INVALID_HANDLE)break;
      Sleep(5);
   }
   if(f==INVALID_HANDLE){fault=true;return false;}
   FileSeek(f,0,SEEK_END);
   if(FileWriteString(f,s)!=StringLen(s))fault=true;
   FileFlush(f);a.seq=(long)FileTell(f);FileClose(f);
   return !fault;
}
bool restore(){
   if(!FileIsExist(dir+"events"))return true;
   int f=FileOpen(dir+"events",FILE_READ|FILE_TXT|FILE_ANSI|FILE_SHARE_READ);
   if(f==INVALID_HANDLE)return false;
   string v[];
   while(!FileIsEnding(f)){
      string s=FileReadString(f);
      if(StringSplit(s,'|',v)!=29){FileClose(f);return false;}
      Leg a={};
      a.id=I(v[2]);a.group=v[3];a.index=(int)I(v[4]);a.side=v[5]=="1"?1:-1;
      a.opened=I(v[6]);a.entry=D(v[7]);a.initial=D(v[8]);a.target=D(v[9]);a.volume=D(v[10]);
      a.sl=D(v[11]);a.tp=D(v[12]);a.automatic=v[13]=="1";a.trail=v[14]=="1";a.stage=(int)I(v[15]);
      a.first=D(v[16]);a.second=D(v[17]);a.finalLeg=v[18]=="1";a.release=D(v[19]);a.method=(int)I(v[20]);
      a.gap=D(v[21]);a.step=D(v[22]);a.lock=D(v[23]);a.exitArmed=D(v[24])<0;a.be=MathAbs(D(v[24]));a.mins=(int)I(v[25]);
      a.exitSent=v[0]=="beSent";a.manual=v[26]=="1";a.locked=D(v[27]);a.closed=v[28]=="1";a.seq=(long)FileTell(f);
      int i=find(a.id);
      if(i<0){i=ArraySize(legs);ArrayResize(legs,i+1);}
      legs[i]=a;
   }
   FileClose(f);return true;
}
void compact(){
   int n=0;
   for(int i=0;i<ArraySize(legs);i++)if(!legs[i].closed){if(n!=i)legs[n]=legs[i];n++;}
   ArrayResize(legs,n);
}
bool selectLeg(const Leg &a){
   for(int i=PositionsTotal()-1;i>=0;i--)
      if(PositionGetTicket(i)>0 && PositionGetInteger(POSITION_IDENTIFIER)==a.id &&
         PositionGetString(POSITION_SYMBOL)==_Symbol && PositionGetInteger(POSITION_MAGIC)==Magic)return true;
   return false;
}
bool unchanged(const Leg &a){
   return selectLeg(a) && PositionGetDouble(POSITION_SL)==a.sl &&
      PositionGetDouble(POSITION_TP)==a.tp && PositionGetDouble(POSITION_VOLUME)==a.volume;
}
void yieldGroup(string group,string kind){
   for(int i=0;i<ArraySize(legs);i++){
      Leg a=legs[i];
      if(a.group!=group || a.closed)continue;
      if(selectLeg(a)){
         a.sl=PositionGetDouble(POSITION_SL);a.tp=PositionGetDouble(POSITION_TP);
         a.volume=PositionGetDouble(POSITION_VOLUME);
      }
      a.manual=true;a.automatic=false;a.trail=false;a.exitArmed=false;
      record(a,kind);legs[i]=a;
   }
}
bool reconcile(){
   if(!validAccount() || !TerminalInfoInteger(TERMINAL_CONNECTED))return false;
   for(int i=0;i<ArraySize(legs);i++){
      Leg a=legs[i];
      if(a.closed)continue;
      if(selectLeg(a)){
         if(!unchanged(a))yieldGroup(a.group,"manual");
         continue;
      }
      if(!HistorySelectByPosition(a.id))return false;
      int n=HistoryDealsTotal();
      if(n<2)return false;
      ulong deal=HistoryDealGetTicket(n-1);
      long side=HistoryDealGetInteger(deal,DEAL_ENTRY);
      if(side!=DEAL_ENTRY_OUT && side!=DEAL_ENTRY_OUT_BY)return false;
      double net=0;
      for(int j=0;j<n;j++){
         ulong d=HistoryDealGetTicket(j);
         net+=(HistoryDealGetInteger(d,DEAL_ENTRY)==DEAL_ENTRY_IN?1:-1)*HistoryDealGetDouble(d,DEAL_VOLUME);
      }
      if(MathAbs(net)>0.0000001)return false;
      long reason=HistoryDealGetInteger(deal,DEAL_REASON);
      if((!a.exitSent && reason!=DEAL_REASON_SL && reason!=DEAL_REASON_TP) || HistoryDealGetDouble(deal,DEAL_VOLUME)<a.volume-1e-7 ||
         HistoryDealGetDouble(deal,DEAL_SL)!=a.sl || HistoryDealGetDouble(deal,DEAL_TP)!=a.tp)
         yieldGroup(a.group,"manual");
      legs[i].closed=true;record(legs[i],"exit");
   }
   compact();dirty=false;
   return !fault;
}
bool groupOK(string group){
   for(int i=0;i<ArraySize(legs);i++)
      if(legs[i].group==group && !legs[i].closed && !unchanged(legs[i]))return false;
   return true;
}
string sendChecked(MqlTradeRequest &r,string group,double minimum=0){
   MqlTradeCheckResult check={};
   MqlTradeResult res={};
   r.magic=Magic;r.symbol=_Symbol;
   if(!ready() || !OrderCheck(r,check))return "check-"+(string)check.retcode;
   if(!groupOK(group) || !ready())return "changed";
   if(minimum>0 && (!PositionSelectByTicket(r.position) ||
      PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP)<minimum))return "wait";
   if(!OrderSend(r,res) || res.retcode!=TRADE_RETCODE_DONE)return "broker-"+(string)res.retcode;
   return "OK";
}
string modify(Leg &a,double sl,double tp,string kind){
   sl=P(sl);tp=P(tp);
   if(!positive(sl) || (kind!="edit" && a.sl>0 && a.side*(sl-a.sl)<0) || tp<0 || !unchanged(a))return "limits";
   MqlTradeRequest r={};
   r.action=TRADE_ACTION_SLTP;r.position=(ulong)PositionGetInteger(POSITION_TICKET);r.sl=sl;r.tp=tp;
   string result=sendChecked(r,a.group);
   if(result!="OK")return result;
   a.sl=sl;a.tp=tp;
   if(!record(a,kind))return "log";
   return "OK";
}
void trailLeg(Leg &a){
   if(a.manual || a.closed || (!a.automatic && !a.trail) || a.sl<=0 || !unchanged(a))return;
   double price=PositionGetDouble(POSITION_PRICE_CURRENT);
   double profit=PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP);
   int d=a.side;
   double sl=a.sl,tp=a.tp;
   bool near=a.finalLeg && tp>0 && d*(tp-a.entry)>0 && d*(price-a.entry)+1e-8>=d*(tp-a.entry)*a.release/100;
   Leg next=a;
   if(a.stage==0){
      if(profit<=0 || ((a.finalLeg && a.index==0)?!near:d*(price-a.first)<0))return;
      double lock=P(a.entry+d*a.lock);
      if(d*(price-lock)<=0)return;
      if(d*(lock-sl)>0)sl=lock;
      next.locked=price;next.stage=1;next.trail=true;
   }else if(a.trail && d*(price-a.locked)>0){
      double gap=a.gap*(a.method==2?MathAbs(a.entry-a.initial):1);
      double advance=d*(price-sl)-gap;
      if(a.method==1)advance=MathFloor(advance/a.step)*a.step;
      sl=P(sl+d*MathMax(0,advance));
   }
   if(near && profit>0 && next.trail){tp=0;next.stage=2;}
   if(sl==a.sl && tp==a.tp){
      if(next.stage!=a.stage && record(next,"stage"))a=next;
      return;
   }
   if(modify(next,sl,tp,"move")=="OK")a=next;
}

double exposure(){
   double total=0;
   for(int i=PositionsTotal()-1;i>=0;i--){
      if(!PositionGetTicket(i))return -1;
      if(PositionGetString(POSITION_SYMBOL)!=_Symbol)continue;
      double sl=PositionGetDouble(POSITION_SL),pnl;
      if(sl<=0 || !OrderCalcProfit((ENUM_ORDER_TYPE)PositionGetInteger(POSITION_TYPE),_Symbol,
         PositionGetDouble(POSITION_VOLUME),PositionGetDouble(POSITION_PRICE_OPEN),sl,pnl))return -1;
      total+=MathMax(0,-pnl);
   }
   return total;
}
string closeLeg(Leg &a,double minimum=0){
   if(!unchanged(a))return "changed";
   MqlTradeRequest r={};
   r.action=TRADE_ACTION_DEAL;r.position=(ulong)PositionGetInteger(POSITION_TICKET);
   r.type=a.side==1?ORDER_TYPE_SELL:ORDER_TYPE_BUY;
   r.volume=a.volume;r.type_filling=ORDER_FILLING_FOK;
   r.price=SymbolInfoDouble(_Symbol,a.side==1?SYMBOL_BID:SYMBOL_ASK);
   return sendChecked(r,a.group,minimum);
}
string checkExit(Leg &a){
   if(!a.exitArmed || a.closed || !unchanged(a))return "changed";
   if(PositionGetDouble(POSITION_PROFIT)+PositionGetDouble(POSITION_SWAP)<a.be)return "OK";
   string result=closeLeg(a,a.be);
   if(result=="wait")return "OK";
   a.exitArmed=false;a.exitSent=result=="OK";
   if(!record(a,result=="OK"?"beSent":"beFailed"))return "log";
   if(result!="OK")Print("BE close failed ",a.id," ",result);
   return result;
}
string enter(string &v[]){
   if(ArraySize(v)<21 || GetTickCount64()-lastEntry<2000)return "duplicate-or-size";
   int d=(int)I(v[4]),count=(int)I(v[17]),method=(int)I(v[10]);
   double lot=D(v[5]),base=D(v[6]),cap=D(v[7]),limit=D(v[8]);
   bool automatic=v[9]=="1";
   double gap=D(v[11]),step=D(v[12]),lock=D(v[13]),be=D(v[14]),release=D(v[15]);
   if((d!=1 && d!=-1) || count<1 || count>10 || ArraySize(v)!=18+3*count ||
      !positive(lot) || !positive(base) || !positive(gap) || !positive(step) || !positive(lock) ||
      !positive(be) || be>=1 || method<0 || method>2 || release<1 || release>99 || cap<0 || limit<0 ||
      (automatic && count!=3) || SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE)!=100)return "invalid";
   double risk=exposure(),total=0;
   if(risk<0)return "unprotected";
   int finalLeg=0;
   MqlTradeRequest orders[10];
   for(int i=0;i<count;i++){
      double dist=D(v[18+3*i]),target=D(v[19+3*i]);
      if(!positive(dist)||!positive(target)||((automatic || v[20+3*i]=="1") && lock>=D(v[19])))return "distance";
      if(automatic && i>0 && target<=D(v[16+3*i]))return "target-order";
      if(target>=D(v[19+3*finalLeg]))finalLeg=i;
      MqlTradeRequest r={};
      r.action=TRADE_ACTION_DEAL;r.symbol=_Symbol;r.magic=Magic;r.type=d==1?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
      r.volume=lot;r.type_filling=ORDER_FILLING_FOK;r.price=base;
      r.comment="AB3-"+v[2]+"-"+(string)i;
      r.sl=P(base-d*dist);r.tp=P(base+d*target);
      double pnl;
      MqlTradeCheckResult check={};
      if(r.sl<=0 || r.tp<=0 || d*(r.tp-base)<=0 || !OrderCalcProfit(r.type,_Symbol,lot,base,r.sl,pnl) ||
         pnl>=0 || !OrderCheck(r,check))return "preflight-"+(string)check.retcode;
      total-=pnl;orders[i]=r;
   }
   if((cap>0 && risk+total>cap+.001) || (limit>0 && total>limit+.001))return "risk";
   lastEntry=GetTickCount64();
   double spent=0;
   for(int i=0;i<count;i++){
      MqlTick tick;
      if(!ready() || !groupOK(v[2]) || !SymbolInfoTick(_Symbol,tick) ||
          GetTickCount64()-(ulong)I(v[1])>4000)return "expired-or-changed";
      double price=d==1?tick.ask:tick.bid,pnl;
      MqlTradeRequest r=orders[i];
      r.price=price;
      double current=exposure();
      if(current<0 || MathAbs(price-base)>.15 || !OrderCalcProfit(r.type,_Symbol,lot,price,r.sl,pnl) ||
         pnl>=0 || (cap>0 && current-pnl>cap+.001) || (limit>0 && spent-pnl>limit+.001))return "price-risk";
      MqlTradeCheckResult check={};
      MqlTradeResult res={};
      if(!OrderCheck(r,check) || !ready() || !groupOK(v[2]) || GetTickCount64()-(ulong)I(v[1])>4000)return "recheck";
      if(!OrderSend(r,res) || res.retcode!=TRADE_RETCODE_DONE)return "broker-"+(string)res.retcode;
      Leg a={};
      a.id=(long)res.order;a.group=v[2];a.index=i;a.side=d;
      if(!selectLeg(a))return "verify-position";
      a.entry=PositionGetDouble(POSITION_PRICE_OPEN);a.opened=PositionGetInteger(POSITION_TIME);
      a.sl=PositionGetDouble(POSITION_SL);a.tp=PositionGetDouble(POSITION_TP);a.volume=PositionGetDouble(POSITION_VOLUME);
      a.initial=a.sl;a.target=a.tp;a.first=orders[0].tp;a.second=automatic?orders[1].tp:0;
      a.finalLeg=i==finalLeg;a.automatic=automatic && i>0;a.trail=v[20+3*i]=="1";
      a.release=release;a.method=method;a.gap=gap;a.step=step;a.lock=lock;a.be=be;a.mins=(int)I(v[16]);
      int k=ArraySize(legs);ArrayResize(legs,k+1);legs[k]=a;
      if(a.sl<=0){
         string emergency=closeLeg(a);
         record(legs[k],"emergency");
         return "missing-SL-"+emergency;
      }
      if(!record(legs[k],"open"))return "log";
      if(a.sl!=r.sl || a.tp!=r.tp || a.volume!=lot){
         yieldGroup(a.group,"manual");return "limits-changed";
      }
      if(!OrderCalcProfit(r.type,_Symbol,a.volume,a.entry,a.sl,pnl))return "verify-risk";
      spent+=MathMax(0,-pnl);
   }
   return "OK";
}
string command(string &v[]){
   if(!ready() || !reconcile())return "disabled-or-history";
   if(v[3]=="ping")return "OK";
   if(v[3]=="entry")return enter(v);
   if(ArraySize(v)!=11)return "size";
   int k=find(I(v[4]));
   if(k<0)return "unknown";
   Leg a=legs[k];
   if(a.seq!=I(v[5]) || a.sl!=D(v[6]) || a.tp!=D(v[7]) || a.volume!=D(v[8]) || !unchanged(a))return "refresh";
   string op=v[3];
   if(op=="beExit" || op=="beCancel"){
      if(op=="beExit"){
         double target=D(v[9]);
         if(a.exitArmed || !positive(target) || target>=1 || a.sl<=0)return "BE";
         a.be=target;a.exitArmed=true;a.manual=true;a.trail=false;a.automatic=false;
      }else a.exitArmed=false;
      if(!record(a,op))return "log";
      legs[k]=a;
      return a.exitArmed?checkExit(legs[k]):"OK";
   }
   if(op=="editTrail" || op=="editFixed"){
      double stop=P(D(v[9])),target=P(D(v[10]));
      if(!positive(stop) || a.side*(PositionGetDouble(POSITION_PRICE_CURRENT)-stop)<=0 || target<0 || (target==0 && a.tp!=0))return "limits";
      a.exitArmed=false;a.automatic=false;a.trail=op=="editTrail";a.manual=!a.trail;
      string result="OK";
      if(stop!=a.sl || target!=a.tp)result=modify(a,stop,target,"edit");
      else if(!record(a,"edit"))return "log";
      if(result=="OK")legs[k]=a;
      return result;
   }
   if(op=="auto" || op=="trail"){
      a.exitArmed=false;
      if(a.sl<=0 || (op=="auto" && (a.second<=0 || a.index==0)))return "plan";
      if((op=="auto" && a.automatic) || (op=="trail" && (a.trail || a.automatic))){
         yieldGroup(a.group,"stop");return "OK";
      }
      a.manual=false;
      if(op=="auto"){a.automatic=true;if(a.stage>0)a.trail=true;}
      else a.trail=true;
      if(!record(a,"toggle"))return "log";
      legs[k]=a;return "OK";
   }
   if(op!="close")return "operation";
   yieldGroup(a.group,"stop");
   if(!unchanged(a))return "changed";
   return closeLeg(legs[k]);
}
void poll(){
   string name=dir+"command";
   if(!FileIsExist(name))return;
   int f=FileOpen(name,FILE_READ|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE)return;
   string s=FileReadString(f);FileClose(f);
   if(!FileDelete(name))return;
   string v[];
   if(StringSplit(s,'|',v)<4 || v[0]!=session || StringLen(v[2])!=16)return;
   ulong issued=(ulong)I(v[1]);
   static ulong latest=0;
   string result="stale";
   if(issued>latest && GetTickCount64()-issued<1800){
      latest=issued;result=command(v);
   }
   publish("reply",v[2]+"|"+result);
}
void manage(){
   ulong t=GetTickCount64();
   if(!ready() || ArraySize(legs)==0 || t-lastMove<150)return;
   lastMove=t;
   if(!reconcile())return;
   for(int i=0;i<ArraySize(legs);i++){
      if(legs[i].exitArmed){checkExit(legs[i]);if(!legs[i].exitArmed)return;}
      else trailLeg(legs[i]);
   }
}
int OnInit(){
   if(MQLInfoInteger(MQL_TESTER))return INIT_FAILED;
   login=AccountInfoInteger(ACCOUNT_LOGIN);server=AccountInfoString(ACCOUNT_SERVER);
   if(!validAccount() || StringFind(_Symbol,"XAUUSD")!=0)return INIT_FAILED;
   dir="AB3_"+(string)login+"_"+server+"_"+_Symbol+"\\";
   session=(string)GetTickCount64();
   mutex=FileOpen(dir+"owner",FILE_BIN|FILE_WRITE);
   if(mutex==INVALID_HANDLE || !restore() || !EventSetMillisecondTimer(100))return INIT_FAILED;
   compact();
   if(!publish("capabilities",session+"|111"))return INIT_FAILED;
   Print("AB3 v1.11 ready on ",_Symbol);
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){
   EventKillTimer();
   if(mutex!=INVALID_HANDLE){
      publish("ready",session+"|0|0");FileClose(mutex);
   }
}
void OnTradeTransaction(const MqlTradeTransaction &trans,const MqlTradeRequest &request,const MqlTradeResult &result){
   dirty=true;
}
void OnTick(){manage();}
void OnTimer(){
   ulong t=GetTickCount64();
   if(t-beat>=750){publish("ready",session+"|"+(string)t+"|"+B(ready()));beat=t;}
   poll();
   if(dirty && ArraySize(legs)>0)reconcile();
   manage();
}
