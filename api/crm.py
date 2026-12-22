import base64
import os,json,ssl,gzip,hashlib,hmac,secrets,uuid,datetime,decimal,time
from http.server import BaseHTTPRequestHandler
from http.cookies import SimpleCookie
from urllib.parse import urlparse,parse_qs
import pymysql

TERRASAN_PRODUCTS=[
 ('jarvis','Jarvis CRM','Gestão de empresas, contatos, agenda, propostas e oportunidades comerciais.'),
 ('valor','Portal O Valor Capital','Cobertura de economia, finanças e negócios, com espaços para campanhas e projetos editoriais.'),
 ('brasil','Portal Brasil On','Notícias e projetos de conteúdo para públicos de diferentes regiões do Brasil.'),
 ('comunicacao','Comunicação','Planejamento da comunicação institucional e do relacionamento com o público.'),
 ('midia','Mídia','Planejamento e distribuição de campanhas nos portais e nas redes sociais do grupo.'),
 ('publicidade','Publicidade','Criação de campanhas, anúncios e projetos publicitários sob medida.'),
 ('noticias','Notícias','Pautas, entrevistas e reportagens de interesse público.'),
 ('conteudos','Conteúdos','Produção de artigos, materiais institucionais e séries especiais.'),
 ('infoprodutos','Infoprodutos','Livros digitais, planilhas automatizadas, calculadoras e projeções financeiras.'),
 ('tecnologia','Tecnologia','Planejamento de soluções digitais e integração de ferramentas empresariais.'),
 ('automacao','Automação','Integração de processos e execução de tarefas recorrentes.'),
 ('ia','Inteligência Artificial','Agentes digitais e assistentes adaptados ao atendimento e à operação.'),
 ('web','Desenvolvimento Web','Criação de sites institucionais e portais.'),
 ('sistemas','Sistemas','Desenvolvimento de sistemas personalizados, da concepção à entrega.'),
 ('lojas','E-commerce','Implantação de lojas virtuais, catálogos e integrações comerciais.'),
 ('saude','Saúde','Planos de saúde individuais, empresariais e por adesão pela Lions.'),
 ('protecao','Proteção Financeira','Seguros de vida e garantia de renda para pessoas e profissionais pela Lions.'),
 ('rc','Responsabilidade Civil','Coberturas de responsabilidade civil para profissionais e empresas pela Lions.'),
 ('negocios','Negócios','Parcerias comerciais, representação e desenvolvimento de oportunidades.'),
 ('obras','Construção Civil','Inteligência comercial para construtoras, fornecedores e profissionais do setor.'),
 ('consultoria','Consultoria','Diagnóstico e planejamento de processos comerciais e soluções digitais.'),
]
def catalog_id(base,key):
 return str(uuid.uuid5(uuid.NAMESPACE_URL,'grupoterrasan.com.br/jarvis/products/'+base+'/'+key))

BASES={'marketing_online':'Marketing Online','sucesso_cliente':'Sucesso do Cliente','lojas_marketplace':'Lojas do Marketplace','construtoras':'Acervo de construtoras','fornecedores':'Acervo de fornecedores'}
AREA_SOURCE={'marketing_online':'fornecedores','sucesso_cliente':'fornecedores','lojas_marketplace':'fornecedores'}
AREA_OWNER={'marketing_online':'AECWEB','sucesso_cliente':'Sucesso do Cliente','lojas_marketplace':'Lojas do Mkplace'}
CONSTRUCTION_AREAS={'rede_obras':'Rede de Obras','construcompras':'Construcompras Construtor','construmanager':'Construmanager','facilities':'Manutenção & Facilities','construpoint':'Construpoint'}
BASES.update(CONSTRUCTION_AREAS)
AREA_SOURCE.update({area:'construtoras' for area in CONSTRUCTION_AREAS})
AREA_OWNER.update(CONSTRUCTION_AREAS)
KINDS={'invoices','notes','tasks','proposals','products','tickets','opportunities','competitors','support'}
SUPPORT_CM_AREAS=set(AREA_SOURCE.keys())
SUPPORT_RDO_AREAS={area for area,source in AREA_SOURCE.items() if source=='fornecedores'}
def support_channels(area):
 if area in SUPPORT_RDO_AREAS:return {'CM','RDO'}
 if area in SUPPORT_CM_AREAS:return {'CM'}
 return set()
ROLES={'admin','editor','reader'}
def password_hash(password):
 salt=secrets.token_hex(16)
 return 'pbkdf2$600000$'+salt+'$'+hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),600000).hex()
# Temporary single-account policy. Keep historical users and their records intact.
def is_current_master(row):
 if not row or row.get('role')!='admin':return False
 identity=hashlib.sha256(row['login'].strip().casefold().encode()).hexdigest()
 return hmac.compare_digest(identity,'068e7ca722ab965d96e2d58c724c331d15b3734ce234abbf281af94a79f64295')

def verify_password(password,encoded):
 try:
  algo,n,salt,digest=encoded.split('$')
  return algo=='pbkdf2' and hmac.compare_digest(hashlib.pbkdf2_hmac('sha256',password.encode(),bytes.fromhex(salt),int(n)).hex(),digest)
 except (ValueError,TypeError):return False
def social_url(network,value):
 import re
 value=clean(value,512)
 if not value:return ''
 instagram=network=='instagram'
 domain='instagram.com' if instagram else 'linkedin.com'
 if instagram and re.fullmatch(r'@?[A-Za-z0-9_.]{1,30}',value) and not value.lower().endswith('instagram.com'):
  value='https://www.instagram.com/'+value.lstrip('@')
 if '://' not in value:value='https://'+value
 try:
  u=urlparse(value)
  good=u.scheme=='https' and u.netloc.lower() in (domain,'www.'+domain,'br.'+domain,'m.'+domain) and not u.params
 except ValueError:good=False
 require(good,400,'Use o endereço HTTPS do perfil de '+network+'.')
 path=u.path.strip('/')
 if instagram:
  good=re.fullmatch(r'[a-zA-Z0-9_](?:[a-zA-Z0-9_.]{0,28}[a-zA-Z0-9_])?',path) and '..' not in path and path.lower() not in ('p','explore','direct','accounts','reel','reels','stories','share')
 else:
  good=re.fullmatch(r'(in|company|school|showcase)/([\w-]|%[A-Fa-f0-9]{2}){1,240}',path)
 require(good,400,'Informe o perfil, não uma publicação de '+network+'.')
 return 'https://www.'+domain+'/'+path+'/'

def valid_linkedin_url(value):
 raw=str(value or '')
 if not raw.strip() or '\\' in raw or any(ord(ch)<0x20 or ord(ch)==0x7f for ch in raw):return ''
 raw=raw.strip()
 try:
  u=urlparse(raw)
  if u.scheme!='https' or '@' in u.netloc:return ''
  port,host=u.port,u.hostname
 except ValueError:return ''
 if port not in (None,443) or not host:return ''
 host=host.lower()
 if host!='linkedin.com' and not host.endswith('.linkedin.com'):return ''
 return u.geturl()
CONN_RETRY_ERRNOS={2002,2003,2006,2013}
def _dial(connect_timeout):
 return pymysql.connect(host=os.environ['CRM_DB_HOST'],port=int(os.environ.get('CRM_DB_PORT','4000')),user=os.environ['CRM_DB_USER'],password=os.environ['CRM_DB_PASSWORD'],database='jarvis',ssl=ssl.create_default_context(),connect_timeout=connect_timeout,read_timeout=20,write_timeout=20,autocommit=True,charset='utf8mb4',cursorclass=pymysql.cursors.DictCursor)
def connect():
 try:
  return _dial(15)
 except (OSError,pymysql.err.OperationalError) as e:
  errno=e.args[0] if isinstance(e,pymysql.err.OperationalError) and getattr(e,'args',None) else None
  if isinstance(e,pymysql.err.OperationalError) and errno not in CONN_RETRY_ERRNOS:raise
  print('CRM conexao inicial:',type(e).__name__,errno,'- nova tentativa unica',flush=True)
  time.sleep(0.5)
  return _dial(8)
def unpack(data):return json.loads(gzip.decompress(data))
def pack(data):return gzip.compress(json.dumps(data,ensure_ascii=False,separators=(',',':')).encode(),mtime=0)
def json_value(v):
 if isinstance(v,(datetime.datetime,datetime.date)):return v.isoformat()
 if isinstance(v,decimal.Decimal):return str(v)
 raise TypeError(type(v).__name__)
class APIError(Exception):
 def __init__(self,status,message):self.status=status;self.message=message
def require(condition,status,message):
 if not condition:raise APIError(status,message)
def clean(value,limit=500):
 require(isinstance(value,str) and len(value)<=limit,400,'Valor inválido ou muito longo.')
 return value.strip()
def parse_bases(value):return json.loads(value) if isinstance(value,str) else value
def pagination(query):
 try:offset=int(query.get('offset','0'))
 except ValueError:raise APIError(400,'Página inválida.')
 require(0<=offset<=1000000,400,'Página inválida.')
 return offset

def iso_date(value):
 value=clean(value,10)
 try:parsed=datetime.date.fromisoformat(value)
 except ValueError:raise APIError(400,'Informe uma data válida.')
 require(parsed.isoformat()==value,400,'Informe a data no formato ano-mês-dia.')
 return value

def date_sub_clamped(iso,days):
 try:return (datetime.date.fromisoformat(iso)-datetime.timedelta(days=days)).isoformat()
 except OverflowError:return datetime.date.min.isoformat()

def valid_cnpj(doc):
 if not doc or len(doc)!=14 or not doc.isascii() or not doc.isdigit() or doc==doc[0]*14:return False
 def digit(nums,weights):
  r=sum(int(n)*w for n,w in zip(nums,weights))%11
  return '0' if r<2 else str(11-r)
 d1=digit(doc[:12],[5,4,3,2,9,8,7,6,5,4,3,2])
 if d1!=doc[12]:return False
 return digit(doc[:12]+d1,[6,5,4,3,2,9,8,7,6,5,4,3,2])==doc[13]
PHONE_SEARCH_CHARS=set('0123456789 ()-+.')
def phone_digits(text):
 text=(text or '').strip()
 if not text or any(ch not in PHONE_SEARCH_CHARS for ch in text):return ''
 digits=''.join(ch for ch in text if ch.isdigit())
 return digits if len(digits)>=4 else ''

def canonical_company(c,base,ident):
 if not ident:return ident
 c.execute('SELECT target_id FROM company_alias WHERE base=%s AND source_id=%s',(base,ident));alias=c.fetchone()
 return alias['target_id'] if alias else ident

def inactive_sql(alias,field='legal_name'):
 return "LOWER(CONCAT_WS(' ',"+alias+".name,"+alias+"."+field+")) REGEXP '(^|[^a-z0-9])inativ[ao]s?([^a-z0-9]|$)'"

def company_members(c,base,ident):
 ident=canonical_company(c,base,ident)
 c.execute('SELECT source_id FROM company_alias WHERE base=%s AND target_id=%s',(base,ident))
 return [ident]+[r['source_id'] for r in c.fetchall()]

def page_window(query,total,limit):
 pages=max(1,(total+limit-1)//limit)
 if query.get('page'):
  page=int(query['page']);require(page>=1,400,'Informe uma página a partir de 1.');offset=(page-1)*limit
 else:offset=pagination(query)
 offset=min(offset,(pages-1)*limit)
 return {'total':total,'total_pages':pages,'page':offset//limit+1,'offset':offset,'limit':limit}

RECORD_STATUSES={'Aberto','Em andamento','Pendente','Agendado','Concluído','Cancelado','Arquivado','Contratado','Perdido','Descartado'}
NOTE_DAY="COALESCE((SELECT op.activity_date FROM record_operations op WHERE op.record_id=records.id AND op.base=records.base),DATE(records.updated_at))"
def record_filter(base,query,kind=None):
 where=['base=%s'];args=[base]
 if kind=='tasks' and query.get('agenda')=='1':
  where.append("(kind='tasks' OR (kind='notes' AND COALESCE(due_date,'')<>'' AND status<>'Importado'))")
 elif kind:where.append('kind=%s');args.append(kind)
 if kind=='notes' and query.get('note_title'):
  where.append("title=%s");args.append(clean(query['note_title'],500))
 if kind=='notes' and query.get('author'):
  where.append("(EXISTS (SELECT 1 FROM record_operations o JOIN users u ON u.id=o.assignee_id WHERE o.record_id=records.id AND o.base=records.base AND u.name LIKE %s) OR (status='Importado' AND title LIKE %s))")
  author='%'+clean(query['author'],100)+'%';args.extend([author,author])
 if query.get('company_id'):
  company=clean(query['company_id'],64);where.append('company_id IN (SELECT source_id FROM company_alias WHERE base=%s AND target_id=%s UNION SELECT %s)');args.extend([AREA_SOURCE.get(base,base),company,company])
 if query.get('recovery')=='1' and kind=='proposals':
  where.append("status IN ('Perdido','Cancelado','Descartado')")
 if query.get('status'):where.append('status=%s');args.append(clean(query['status'],40))
 if query.get('only_open')=='1':where.append("status NOT IN ('Concluído','Concluída','Arquivado','Cancelado','Contratado','Perdido','Descartado')")
 if query.get('native_only')=='1':where.append('EXISTS (SELECT 1 FROM record_operations ro WHERE ro.record_id=records.id AND ro.base=records.base)')
 if query.get('assignee_id'):
  where.append('EXISTS (SELECT 1 FROM record_operations ro WHERE ro.record_id=records.id AND ro.base=records.base AND ro.assignee_id=%s)');args.append(clean(query['assignee_id'],36))
 for field in ['stage','temperature']:
  if query.get(field):
   where.append('EXISTS (SELECT 1 FROM record_operations ro WHERE ro.record_id=records.id AND ro.base=records.base AND ro.'+field+'=%s)');args.append('' if query[field]=='__empty__' else clean(query[field],64))
 if query.get('q'):
  pattern='%'+clean(query['q'],100).replace('!','!!').replace('%','!%').replace('_','!_')+'%'
  if query.get('search_body')=='1':where.append("(title LIKE %s ESCAPE '!' OR body LIKE %s ESCAPE '!')");args.extend([pattern,pattern])
  else:where.append("title LIKE %s ESCAPE '!'");args.append(pattern)
 date_field=query.get('date_field','updated_at')
 require(date_field in {'updated_at','due_date','decision_date'},400,'Campo de data inválido.')
 column='updated_at' if date_field=='updated_at' else "(CASE WHEN due_date REGEXP '^[0-9]{4}-[0-9]{2}-[0-9]{2}$' THEN due_date WHEN due_date REGEXP '^[0-9]{2}/[0-9]{2}/[0-9]{4}$' THEN CONCAT(SUBSTRING(due_date,7,4),'-',SUBSTRING(due_date,4,2),'-',SUBSTRING(due_date,1,2)) ELSE NULL END)"
 if kind=='notes' and query.get('history')=='1':column=NOTE_DAY
 if date_field=='decision_date':column='(SELECT ro.decision_date FROM record_operations ro WHERE ro.record_id=records.id AND ro.base=records.base)'
 start=iso_date(query['from']) if query.get('from') else None
 end=iso_date(query['to']) if query.get('to') else None
 require(not(start and end) or start<=end,400,'A data inicial deve ser anterior à final.')
 if start:where.append(column+'>=%s');args.append(start)
 if end:
  if date_field=='updated_at' and column=='updated_at':
   require(end<'9999-12-31',400,'Data final fora do intervalo permitido.')
   where.append(column+'<%s');args.append((datetime.date.fromisoformat(end)+datetime.timedelta(days=1)).isoformat())
  else:where.append(column+'<=%s');args.append(end)
 return ' AND '.join(where),args
class handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,status,data,cookie=None):
  body=json.dumps(data,ensure_ascii=False,default=json_value).encode()
  self.send_response(status)
  for k,v in {'Content-Type':'application/json; charset=utf-8','Cache-Control':'no-store','X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY','Referrer-Policy':'same-origin'}.items():self.send_header(k,v)
  if cookie:self.send_header('Set-Cookie',cookie)
  self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
 def do_GET(self):self.run_api()
 def do_POST(self):self.run_api()
 def do_PATCH(self):self.run_api()
 def do_DELETE(self):self.send(405,{'error':'Exclusão não disponível. Use o arquivamento.'})
 def run_api(self):
  db=None
  try:
   query={k:v[-1] for k,v in parse_qs(urlparse(self.path).query).items()};action=query.get('action','session')
   body={}
   if self.command!='GET':
    origins=set(os.environ.get('CRM_ALLOWED_ORIGINS','https://www.grupoterrasan.com.br,https://grupoterrasan.com.br').split(','))
    require(self.headers.get('Origin') in origins or (action=='inbound' and not self.headers.get('Origin') and self.headers.get('Authorization','').startswith('Bearer ')),403,'Origem não autorizada.')
    require(self.headers.get('Content-Type','').split(';')[0]=='application/json',415,'Envie JSON.')
    length=int(self.headers.get('Content-Length','0'));require(0<length<=(1600000 if action in ('documents','records','customer_page') else 65536),413,'Requisição muito grande.')
    body=json.loads(self.rfile.read(length));require(isinstance(body,dict),400,'Requisição inválida.')
   db=connect()
   with db.cursor() as c:
    if action in ('agenda_feed','inbound','totals'):return self.connector(db,c,query,body)
    if action=='daily' or (action=='session' and self.headers.get('User-Agent','').startswith('vercel-cron')):return self.daily(db,c)
    if action=='customer_page':return self.customer_page(db,c,body)
    if action=='login':
     require(self.command=='POST',405,'Método inválido.')
     login=clean(body.get('login',''),100).lower();password=clean(body.get('password',''),256)
     bucket=hashlib.sha256(('login:'+login).encode()).hexdigest()
     c.execute('INSERT INTO login_attempts(bucket,attempts,window_start) VALUES(%s,1,UTC_TIMESTAMP()) ON DUPLICATE KEY UPDATE attempts=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 15 MINUTE),1,attempts+1),window_start=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 15 MINUTE),UTC_TIMESTAMP(),window_start)',(bucket,))
     c.execute('SELECT attempts FROM login_attempts WHERE bucket=%s',(bucket,));require(c.fetchone()['attempts']<=10,429,'Muitas tentativas. Aguarde 15 minutos.')
     c.execute('SELECT * FROM users WHERE login=%s AND active=TRUE',(login,));user=c.fetchone()
     encoded=user['password_hash'] if user else 'pbkdf2$600000$'+'00'*16+'$'+'00'*32
     valid=verify_password(password,encoded);require(valid and is_current_master(user),401,'Login ou senha incorretos.')
     c.execute('DELETE FROM login_attempts WHERE bucket=%s',(bucket,))
     c.execute('DELETE FROM sessions WHERE expires_at<UTC_TIMESTAMP()')
     token=secrets.token_urlsafe(32)
     c.execute('INSERT INTO sessions(token_hash,user_id,expires_at) VALUES(%s,%s,DATE_ADD(UTC_TIMESTAMP(),INTERVAL 8 HOUR))',(hashlib.sha256(token.encode()).hexdigest(),user['id']))
     return self.send(200,{'ok':True},self.cookie(token))
    cookies=SimpleCookie();cookies.load(self.headers.get('Cookie',''));token=cookies['jarvis_session'].value if 'jarvis_session' in cookies else ''
    digest=hashlib.sha256(token.encode()).hexdigest()
    c.execute('SELECT u.id,u.login,u.name,u.role,u.bases FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=%s AND s.expires_at>UTC_TIMESTAMP() AND u.active=TRUE',(digest,));user=c.fetchone()
    require(is_current_master(user),401,'Entre para acessar o CRM.')
    user['bases']=parse_bases(user['bases'])
    if user['role']=='admin':user['bases']=list(BASES)
    if action=='logout':
     require(self.command=='POST',405,'Método inválido.');c.execute('DELETE FROM sessions WHERE token_hash=%s',(digest,));return self.send(200,{'ok':True},self.cookie('',0))
    if action=='session':return self.send(200,{'user':user,'owner_menu':is_current_master(user),'bases':{b:BASES[b] for b in user['bases'] if b in BASES}})
    if action=='earth_studio':
     require(self.command=='GET' and is_current_master(user),403,'Acesso restrito ao titular.')
     from cryptography.hazmat.primitives.ciphers.aead import AESGCM
     secret=os.environ.get('EARTH_STUDIO_KEY','').strip()
     require(len(secret)==64,503,'Estúdio em configuração.')
     packed=base64.b64decode(EARTH_PREVIEW)
     code=AESGCM(bytes.fromhex(secret)).decrypt(packed[:12],packed[12:],None)
     return self.send(200,{'module':code.decode('utf-8')})
    if action=='owner_panel':
     require(self.command=='GET' and is_current_master(user),403,'Acesso restrito ao titular.')
     urls={'admin':'https://www.ovalorcapital.com.br/admin/','group':'/'}
     panel=query.get('panel','')
     require(panel in urls,400,'Painel inválido.')
     return self.send(200,{'url':urls[panel]})
    if action=='users':return self.users(c,user,body)
    if action=='password':return self.change_password(c,user,body)
    base=query.get('base','');require(base in BASES and base in user['bases'],403,'Sem acesso a esta base.')
    if query.get('company_id'):query['company_id']=canonical_company(c,AREA_SOURCE.get(base,base),clean(query['company_id'],64))
    if self.command!='GET':require(user['role'] in {'admin','editor'},403,'Seu acesso permite apenas consulta.')
    if self.command=='GET' and action in {'contacts','companies','records'}:
     bucket=hashlib.sha256(('read:'+user['id']).encode()).hexdigest()
     c.execute('INSERT INTO login_attempts(bucket,attempts,window_start) VALUES(%s,1,UTC_TIMESTAMP()) ON DUPLICATE KEY UPDATE attempts=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 MINUTE),1,LEAST(attempts+1,121)),window_start=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 1 MINUTE),UTC_TIMESTAMP(),window_start)',(bucket,))
     c.execute('SELECT attempts FROM login_attempts WHERE bucket=%s',(bucket,));require(c.fetchone()['attempts']<=120,429,'Muitas consultas. Aguarde um minuto.')
    if action=='suggested_links':
     require(self.command=='GET' and user['role']=='admin',403,'Apenas master.')
     source=AREA_SOURCE.get(base,base)
     c.execute('''SELECT s.contact_id, t.name contact_name, t.phone, t.email, s.evidence, co.id company_id, co.name company_name, co.phone company_phone, co.email company_email
       FROM link_suggestions s JOIN contacts t ON t.base=s.base AND t.id=s.contact_id
       LEFT JOIN company_alias a ON a.base=s.base AND a.source_id=s.company_id
       JOIN companies co ON co.base=s.base AND co.id=COALESCE(a.target_id,s.company_id)
       WHERE s.base=%s AND NOT EXISTS (SELECT 1 FROM company_contacts l WHERE l.base=s.base AND l.contact_id=s.contact_id)
       ORDER BY s.evidence,s.contact_id''',(source,))
     return self.send(200,{'items':c.fetchall()})
    if action=='documents':return self.documents(c,user,base,query,body)
    if action=='privacy':return self.privacy(c,user,base,query,body)
    if action=='operators':
     require(self.command=='GET',405,'Método inválido.')
     return self.send(200,{'items':self.operators(c,base)})
    if action=='contact_link':return self.contact_link(c,user,base,body)
    if action=='merge_companies':return self.merge_companies(c,user,base,query,body)
    if action=='document_duplicates':return self.document_duplicates(c,user,base,query)
    if action=='groups':return self.groups(c,user,base,query,body)
    if action=='productivity':return self.productivity(c,user,base,query)
    if action=='tickets_by_owner':return self.tickets_by_owner(c,user,base,query)
    if action=='pipeline':
     require(self.command=='GET',405,'Método inválido.')
     where,args=record_filter(base,query,'proposals')
     c.execute("SELECT COALESCE(NULLIF(o.stage,''),'Não classificada') stage,COALESCE(NULLIF(o.temperature,''),'Não definida') temperature,r.status,COUNT(*) total,SUM(r.amount) amount FROM (SELECT * FROM records WHERE "+where+") r JOIN record_operations o ON o.record_id=r.id AND o.base=r.base GROUP BY o.stage,o.temperature,r.status ORDER BY o.stage,o.temperature,r.status",args)
     return self.send(200,{'items':c.fetchall()})
    if action=='dashboard':
     require(self.command=='GET',405,'Método inválido.')
     c.execute('SELECT source,rows_done,complete,updated_at FROM import_progress WHERE source LIKE %s',(AREA_SOURCE.get(base,base)+'/%',));imports=c.fetchall()
     c.execute('SELECT kind,status,COUNT(*) AS total FROM records WHERE base=%s GROUP BY kind,status',(base,));counts=c.fetchall()
     today=iso_date(query.get('today') or datetime.date.today().isoformat())
     before=(datetime.date.fromisoformat(today)-datetime.timedelta(days=1)).isoformat() if today>'0001-01-01' else None
     reminders={}
     for label,dates in [('today',{'from':today,'to':today}),('late',{'to':before})]:
      where,args=record_filter(base,{'agenda':'1','assignee_id':user['id'],'date_field':'due_date','only_open':'1',**dates},'tasks')
      c.execute('SELECT COUNT(*) n FROM records WHERE '+where,args);reminders[label]=c.fetchone()['n']
     return self.send(200,{'reminders':reminders,'imports':imports,'records':counts,'other_access':'Empresas e contatos compartilham o cadastro da sua origem. Responsáveis, produtos e atendimentos são separados por área. A migração está em andamento; responsável não identificado indica vínculo ainda não conferido.'})
    if action in {'companies','contacts'}:return self.entities(c,user,base,action,query,body)
    if action=='consolidated':return self.consolidated(c,user,query)
    if action=='linked_activity':return self.linked_activity(c,user,base,query)
    if action=='identity_summary':
     require(self.command=='GET' and is_current_master(user),403,'Restrito.')
     families=self.families(c)
     summary=sorted((b,i,*g[0]) for (b,i),g in families.items())
     links=set();seen=0;dangling=0
     for src in ('construtoras','fornecedores'):
      ids=[i for b,i in families if b==src]
      if not ids:continue
      clause=' WHERE base=%s AND id IN ('+','.join(['%s']*len(ids))+')'
      c.execute('SELECT COUNT(*) n FROM companies'+clause,[src]+ids)
      seen+=c.fetchone()['n']
      c.execute('SELECT l.company_id,l.contact_id,p.id found FROM company_contacts l LEFT JOIN contacts p ON p.base=l.base AND p.id=l.contact_id WHERE l.base=%s AND l.company_id IN ('+','.join(['%s']*len(ids))+')',[src]+ids)
      for r in c.fetchall():
       if r['found'] is None:dangling+=1
       else:links.add((families[src,r['company_id']][0],src,r['contact_id']))
     return self.send(200,{'digest':hashlib.sha256(json.dumps(summary,separators=(',',':')).encode()).hexdigest(),'members':seen,'groups':len(set(g[0] for g in families.values())),'links':len(links),'missing_contacts':dangling})
    if action=='calendar':return self.calendar_api(db,c,user,body)
    if action=='scheduled':return self.scheduled(db,c,user,body)
    if action=='integrations':return self.integrations(db,c,user,body)
    if action=='pages':return self.customer_page(db,c,body,user)
    if action=='social':return self.social(c,user,body)
    if action=='desk_import':
     require(self.command=='POST' and is_current_master(user),403,'Restrito.')
     src=AREA_SOURCE.get(base,base)
     cid=clean(body.get('company'),64)
     data=body.get('rows')
     require(isinstance(data,list) and 0<len(data)<=50 and cid,400,'Selecione de 1 a 50 contatos.')
     db.begin()
     try:
      c.execute('SELECT id FROM companies WHERE base=%s AND id=%s FOR UPDATE',(src,cid));require(c.fetchone(),404,'Empresa indisponível.')
      c.execute('SELECT p.email FROM contacts p JOIN company_contacts l ON p.base=l.base AND p.id=l.contact_id WHERE l.base=%s AND l.company_id=%s',(src,cid))
      used={(r['email'] or '').strip().lower() for r in c.fetchall()}
      inserted=0
      for item in data:
       require(isinstance(item,dict),400,'Linha inválida.')
       name,email,role,phone=[clean(item.get(k,''),200) for k in ['name','email','role','phone']]
       email=email.lower()
       require(name and email.count('@')==1 and '.' in email.split('@')[1] and ' ' not in email,400,'Confira nome e e-mail de cada linha.')
       if email in used:continue
       c.execute('SELECT id FROM contacts WHERE base=%s AND email=%s LIMIT 1',(src,email))
       require(not c.fetchone(),409,'Um e-mail já existe em outro cadastro. Revise os vínculos antes da importação.')
       ident='new-'+str(uuid.uuid4())
       c.execute("INSERT INTO contacts(base,id,name,role,phone,email,payload) VALUES(%s,%s,%s,%s,%s,%s,%s)",(src,ident,name,role,phone,email,pack({'created_in':'Jarvis CSV'})))
       c.execute('INSERT INTO company_contacts(base,company_id,contact_id) VALUES(%s,%s,%s)',(src,cid,ident))
       self.audit(c,user,'save_contacts',base+':'+ident)
       inserted+=1;used.add(email)
      db.commit()
     except Exception:
      db.rollback();raise
     return self.send(200,{'inserted':inserted,'skipped':len(data)-inserted})
    if action=='desk':
     require(is_current_master(user) and self.command in ('GET','POST'),403,'Acesso restrito.')
     uid=str(user['id'])
     bucket='jarvis_desk'
     if self.command=='GET' and query.get('ops')=='2':
      after=clean(query.get('after',''),36)
      c.execute("SELECT id,status,updated_at,body FROM records WHERE base=%s AND kind='desk_item' AND created_by=%s AND status='active' AND id>%s ORDER BY id LIMIT 41",(bucket,uid,after))
      batch=c.fetchall();out=[]
      for row in batch[:40]:
       doc=json.loads(row.pop('body'))
       if doc['value'].get('source')=='ops-v1':
        row.update(data=doc['value'],rev=doc['rev'])
        out.append(row)
      return self.send(200,{'items':out,'next':batch[39]['id'] if len(batch)>40 else ''})
     if self.command=='GET':
      c.execute("SELECT id,title,company_id,status,updated_at,body FROM records WHERE base=%s AND kind='desk_item' AND created_by=%s ORDER BY updated_at DESC,id LIMIT 501",(bucket,uid))
      result=c.fetchall()
      if query.get('id'):
       c.execute("SELECT id,title,status,updated_at,body FROM records WHERE id=%s AND base=%s AND kind='desk_item' AND created_by=%s",(query['id'],bucket,uid))
       result=c.fetchall()
      for row in result:
       data=json.loads(row.pop('body'))
       row.update(data=data['value'] if query.get('id') or (query.get('ops')=='1' and data['value'].get('source')=='ops-v1') else {k:data['value'].get(k) for k in ('title','type','due','company','source')},rev=data['rev'])
      return self.send(200,{'items':result[:500],'more':len(result)>500})
     ident=clean(body.get('id') or str(uuid.uuid4()),36)
     require(len(ident)==36 and isinstance(body.get('data'),dict),400,'Item inválido.')
     if body.get('fieldOwner') is not None:require(str(body.get('fieldOwner'))==uid,403,'Confira a conta usada na coleta.')
     payload=body['data'];title=clean(payload.get('title'),160)
     require(title and payload.get('type') in ('studio','model','note','favorite','query','field','reminder','plan'),400,'Informe o título e o tipo.')
     version=str(uuid.uuid4())
     doc=json.dumps(dict(value=payload,rev=version),ensure_ascii=False,separators=(',',':'))
     require(len(doc.encode())<=42000,400,'Reduza o tamanho deste documento.')
     db.begin()
     try:
      c.execute("SELECT body FROM records WHERE id=%s AND base=%s AND kind='desk_item' AND created_by=%s FOR UPDATE",(ident,bucket,uid))
      previous=c.fetchone()
      require((json.loads(previous['body'])['rev'] if previous else None)==body.get('rev'),409,'Versão alterada. Reabra a biblioteca antes de salvar.')
      state='trash' if payload.get('trash') else 'active'
      if previous:
       c.execute("UPDATE records SET title=%s,status=%s,body=%s,updated_at=UTC_TIMESTAMP() WHERE id=%s AND base=%s AND created_by=%s",(title,state,doc,ident,bucket,uid))
      else:
       c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,%s,'desk_item',%s,%s,%s,%s)",(ident,bucket,title,state,doc,uid))
      self.audit(c,user,'desk_'+state,ident)
      db.commit()
     except Exception:
      db.rollback();raise
     return self.send(200,{'id':ident,'rev':version})
    if action=='desk_history':
     require(is_current_master(user) and self.command=='GET',403,'Restrito.')
     c.execute("SELECT action,entity,created_at FROM audit_log WHERE user_id=%s ORDER BY created_at DESC LIMIT 100",(user['id'],))
     return self.send(200,{'items':c.fetchall()})
    if action=='hub':return self.hub(c,user,base,query)
    if action=='product_catalog':return self.product_catalog(c,user,base,query,body)
    if action=='records':return self.records(c,user,base,query,body)
    if action=='reports':
     require(self.command=='GET',405,'Método inválido.')
     view=query.get('view','geral');require(view in ('geral','relatos_por_dia','empresas_sem_relatos','contatos_com_propostas','descartados'),400,'Visão de relatório inválida.')
     source=AREA_SOURCE.get(base,base)
     if view=='empresas_sem_relatos':
      no_relato="NOT EXISTS (SELECT 1 FROM records r LEFT JOIN company_alias a2 ON a2.base=%s AND a2.source_id=r.company_id WHERE r.base=%s AND r.kind='notes' AND COALESCE(a2.target_id,r.company_id)=p.id)"
      visible="NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=p.base AND ca.source_id=p.id)"
      c.execute('SELECT COUNT(*) total FROM companies p WHERE p.base=%s AND '+visible+' AND '+no_relato,(source,source,base));meta=page_window(query,c.fetchone()['total'],50)
      c.execute('SELECT p.id,p.name,p.city,p.state FROM companies p WHERE p.base=%s AND '+visible+' AND '+no_relato+' ORDER BY p.name,p.id LIMIT %s OFFSET %s',(source,source,base,meta['limit'],meta['offset']))
      return self.send(200,{'view':view,'items':c.fetchall(),**meta})
     if view=='contatos_com_propostas':
      has_proposal="EXISTS (SELECT 1 FROM records r LEFT JOIN company_alias a2 ON a2.base=%s AND a2.source_id=r.company_id WHERE r.base=%s AND r.kind='proposals' AND COALESCE(a2.target_id,r.company_id)=COALESCE(a.target_id,l.company_id))"
      joins=' FROM contacts ct JOIN company_contacts l ON l.base=ct.base AND l.contact_id=ct.id LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id WHERE ct.base=%s AND '+has_proposal
      c.execute('SELECT COUNT(DISTINCT ct.id) total'+joins,(source,source,base));meta=page_window(query,c.fetchone()['total'],50)
      c.execute('SELECT DISTINCT ct.id,ct.name,ct.role,ct.phone,ct.email'+joins+' ORDER BY ct.name,ct.id LIMIT %s OFFSET %s',(source,source,base,meta['limit'],meta['offset']))
      return self.send(200,{'view':view,'items':c.fetchall(),**meta})
     kind=query.get('kind');require(not kind or kind in KINDS,400,'Tipo de registro inválido.')
     if view=='relatos_por_dia':
      where,args=record_filter(base,query,'notes')
      c.execute("SELECT COALESCE((SELECT o.activity_date FROM record_operations o WHERE o.record_id=records.id AND o.base=records.base),DATE(updated_at)) AS day,COUNT(*) AS total FROM records WHERE "+where+" GROUP BY day ORDER BY day DESC",args)
      return self.send(200,{'view':view,'items':c.fetchall(),'base':base,'date_field':query.get('date_field','updated_at'),'from':query.get('from',''),'to':query.get('to','')})
     filtered_query=dict(query,status='Descartado') if view=='descartados' else query
     where,args=record_filter(base,filtered_query,kind)
     c.execute('SELECT kind,status,COUNT(*) AS total,SUM(CASE WHEN kind=\'proposals\' THEN amount ELSE 0 END) AS proposal_amount FROM records WHERE '+where+' GROUP BY kind,status ORDER BY kind,status',args)
     return self.send(200,{'view':view,'items':c.fetchall(),'base':base,'date_field':query.get('date_field','updated_at'),'from':query.get('from',''),'to':query.get('to','')})
    raise APIError(404,'Recurso não encontrado.')
  except APIError as e:self.send(e.status,{'error':e.message})
  except (ValueError,KeyError,TypeError,json.JSONDecodeError,decimal.InvalidOperation):self.send(400,{'error':'Dados inválidos. Confira os campos.'})
  except Exception as e:
   print('CRM error:',type(e).__name__,flush=True);self.send(503,{'error':'Não foi possível concluir. Tente novamente em instantes.'})
  finally:
   if db:db.close()
 def cookie(self,token,age=28800):
  secure='' if os.environ.get('CRM_LOCAL')=='1' else '; Secure'
  return f'jarvis_session={token}; Path=/api/crm; HttpOnly; SameSite=Strict; Max-Age={age}'+secure
 def calendar_api(self,db,c,user,body):
  import base64,http.client,re
  from urllib.parse import urlencode,quote
  from cryptography.fernet import Fernet,InvalidToken
  require(self.command=='POST' and is_current_master(user),403,'Acesso restrito.')
  uid=str(user['id']);op=clean(body.get('op'),20)
  redirect='https://www.grupoterrasan.com.br/crm/calendario.html'
  def settings(p):
   return [os.getenv('JARVIS_'+p.upper()+'_'+s,'') for s in ['CLIENT_ID','CLIENT_SECRET']]
  def load(p):
   c.execute("SELECT body FROM records WHERE id=%s AND base='jarvis_connect' AND kind='calendar' AND created_by=%s",(slot(p),uid))
   row=c.fetchone()
   if not row:return {}
   try:return json.loads(vault(p).decrypt(row['body'].encode()))
   except InvalidToken:return {}
  def slot(p):return str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/calendar/'+uid+'/'+p))
  def vault(p):
   return Fernet(base64.urlsafe_b64encode(hmac.new(os.environ['CRM_DB_PASSWORD'].encode(),('jarvis/calendar/v1/'+uid+'/'+p).encode(),hashlib.sha256).digest()))
  def store(p,obj):
   raw=vault(p).encrypt(json.dumps(obj).encode()).decode()
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_connect','calendar',%s,'active',%s,%s) ON DUPLICATE KEY UPDATE body=%s",(slot(p),p,raw,uid,raw))
  if op=='status':
   return self.send(200,dict(providers={p:dict(ready=all(settings(p)),linked=bool(load(p).get('refresh'))) for p in ('google','microsoft')},redirect=redirect))
  p=clean(body.get('provider'),20)
  require(p in ('google','microsoft'),400,'Calendário inválido.')
  g=p=='google';cfg=load(p)
  if op=='disconnect':
   store(p,{});self.audit(c,user,'calendar_disconnect',p)
   return self.send(200,{'ok':True})
  client,secret=settings(p)
  require(client and secret,409,'Aplicativo ainda não configurado.')
  scope='https://www.googleapis.com/auth/calendar.events.owned' if g else 'offline_access Calendars.ReadWrite'
  microsoft='https://login.microsoftonline.com/common/oauth2/v2.0/'
  if op=='start':
   require(not cfg.get('refresh'),409,'Desconecte a conta anterior antes de continuar.')
   verifier=secrets.token_urlsafe(48)
   state=p+'.'+secrets.token_urlsafe(32)
   store(p,dict(state=state,verifier=verifier,expires=int(time.time())+600))
   args=dict(client_id=client,redirect_uri=redirect,scope=scope,response_type='code',state=state,code_challenge_method='S256',code_challenge=base64.urlsafe_b64encode(hashlib.sha256(verifier.encode()).digest()).decode().rstrip('='))
   if g:args.update(prompt='consent',access_type='offline')
   return self.send(200,{'url':('https://accounts.google.com/o/oauth2/v2/auth' if g else microsoft+'authorize')+'?'+urlencode(args)})
  def remote(host,path,method='GET',payload=None,token=None):
   headers={'Accept':'application/json'}
   if token:headers['Authorization']='Bearer '+token
   raw=None
   if payload is not None:
    headers['Content-Type']='application/json' if token else 'application/x-www-form-urlencoded'
    raw=json.dumps(payload).encode() if token else urlencode(payload).encode()
   con=http.client.HTTPSConnection(host,timeout=6)
   try:
    con.request(method,path,body=raw,headers=headers)
    r=con.getresponse();data=r.read(512000)
    require(200<=r.status<300,409,'A agenda recusou a alteração ou o evento foi alterado. Confira a conta e sincronize novamente.')
    return json.loads(data) if data else {}
   except (OSError,http.client.HTTPException,ValueError):raise APIError(502,'Não houve confirmação do calendário externo.')
   finally:con.close()
  def exchange(fields):
   fields.update(client_id=client,client_secret=secret)
   return remote('oauth2.googleapis.com' if g else 'login.microsoftonline.com','/token' if g else '/common/oauth2/v2.0/token','POST',fields)
  if op=='callback':
   require(cfg.get('expires',0)>time.time() and hmac.compare_digest(cfg.get('state',''),clean(body.get('state'),140)),403,'Conexão expirada. Recomece no Jarvis.')
   out=exchange(dict(grant_type='authorization_code',code=clean(body.get('code'),6000),redirect_uri=redirect,code_verifier=cfg['verifier']))
   require(out.get('refresh_token'),409,'A conta não forneceu acesso contínuo. Revise as permissões.')
   store(p,dict(refresh=out['refresh_token'],account=secrets.token_hex(12)))
   self.audit(c,user,'calendar_connect',p)
   return self.send(200,{'ok':True})
  require(op in ('push','pull') and cfg.get('refresh') and body.get('confirmed') is True,409,'Conecte e confirme o calendário.')
  ident=clean(body.get('id'),36)
  c.execute("SELECT body FROM records WHERE base='jarvis_desk' AND kind='desk_item' AND created_by=%s AND status='active' AND id=%s",(uid,ident))
  row=c.fetchone();require(row,404,'Lembrete indisponível.')
  doc=json.loads(row['body']);d=doc['value']
  require(doc['rev']==body.get('rev') and d.get('source')=='ops-v1' and d.get('category') in ('deal','policy','visit','contract','obra','agenda') and d.get('due'),409,'Reabra um compromisso com data ativa.')
  day=datetime.date.fromisoformat(d['due'])
  match=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/sync/'+uid+'/'+cfg['account']+'/'+ident))
  c.execute("SELECT body FROM records WHERE base='jarvis_connect' AND kind='pair' AND created_by=%s AND id=%s",(uid,match))
  linked=c.fetchone();pair=json.loads(linked['body']) if linked else {}
  require(op=='push' or pair.get('event'),409,'Exporte o compromisso antes de buscar mudanças.')
  keys=exchange(dict(grant_type='refresh_token',refresh_token=cfg['refresh']))
  require(keys.get('access_token'),409,'Renove a autorização.')
  if keys.get('refresh_token'):
   cfg['refresh']=keys['refresh_token'];store(p,cfg)
  path='/calendar/v3/calendars/primary/events' if g else '/v1.0/me/events'
  def events(method='GET',payload=None):
   url=path+('/'+quote(pair['event'],safe='') if pair.get('event') else '')
   return remote('www.googleapis.com' if g else 'graph.microsoft.com',url,method,payload,keys['access_token'])
  def stamp(date):return {'date':str(date)} if g else {'dateTime':str(date)+'T00:00:00','timeZone':'UTC'}
  if op=='push':
   fields=dict(start=stamp(day),end=stamp(day+datetime.timedelta(days=1)))
   title=clean(d['title'],160)
   if g:
    fields['summary']=title
    if not linked:fields['id']=match.replace('-','')
   else:
    fields.update(subject=title,isAllDay=True)
    if not linked:fields['transactionId']=match
   event=events('PATCH' if linked else 'POST',fields)
   if not linked:
    require(event.get('id'),409,'Evento sem confirmação.')
    c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_connect','pair',%s,'active',%s,%s)",(match,p,json.dumps(dict(event=event['id'])),uid))
  else:
   event=events()
   require(event.get('status')!='cancelled' and not event.get('isCancelled') and (event.get('start',{}).get('date') if g else event.get('isAllDay')),409,'Apenas eventos de dia inteiro, não cancelados.')
   date=datetime.date.fromisoformat((event['start']['date'] if g else event['start']['dateTime'][:10]))
   require(2000<=date.year<=9998,409,'Data fora do período aceito.')
   if not body.get('acceptDate'):return self.send(200,{'preview':str(date)})
   require(str(date)==body.get('acceptDate'),409,'A data mudou. Confira novamente.')
   db.begin()
   c.execute("SELECT body FROM records WHERE id=%s AND base='jarvis_desk' AND kind='desk_item' AND created_by=%s AND status='active' FOR UPDATE",(ident,uid))
   current=c.fetchone()
   require(current and json.loads(current['body'])['rev']==doc['rev'],409,'Registro alterado. Reabra o calendário.')
   d['due']=str(date);doc['rev']=str(uuid.uuid4())
   c.execute("UPDATE records SET body=%s,updated_at=UTC_TIMESTAMP() WHERE id=%s",(json.dumps(doc,ensure_ascii=False),ident))
   db.commit()
  self.audit(c,user,'calendar_'+op,ident)
  return self.send(200,{'ok':True})
 def integrations(self,db,c,user,body):
  import re
  require(self.command=='POST' and is_current_master(user),403,'Acesso restrito.')
  op=clean(body.get('op'),20);uid=user['id']
  if op=='status':
   c.execute("SELECT id,title,body FROM records WHERE base='jarvis_connect' AND kind='permission' AND created_by=%s AND status='active' ORDER BY updated_at DESC",(uid,))
   keys=[dict(id=r['id'],label=r['title'],expires=json.loads(r['body'])['expires'],scope=json.loads(r['body'])['scope']) for r in c.fetchall()]
   c.execute("SELECT updated_at FROM records WHERE base='jarvis_connect' AND kind='heartbeat' AND created_by=%s AND updated_at>DATE_SUB(UTC_TIMESTAMP(),INTERVAL 26 HOUR) LIMIT 1",(uid,))
   return self.send(200,dict(items=keys,automatic=bool(c.fetchone())))
  if op=='issue':
   label=clean(body.get('label'),80);scope=clean(body.get('scope'),16)
   require(label and scope in ('inbound','agenda','totals'),400,'Informe nome e finalidade.')
   key=secrets.token_urlsafe(32)
   ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/connect/1/'+key))
   doc=dict(expires=int(time.time())+90*86400,scope=scope)
   db.begin()
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_connect','permission',%s,'active',%s,%s)",(ident,label,json.dumps(doc),uid))
   self.audit(c,user,'enable_'+scope,ident);db.commit()
   return self.send(200,dict(key=key,id=ident,**doc))
  if op=='revoke':
   ident=clean(body.get('id'),36)
   db.begin()
   c.execute("UPDATE records SET status='revoked' WHERE id=%s AND base='jarvis_connect' AND kind='permission' AND created_by=%s",(ident,uid))
   self.audit(c,user,'revoke_access',ident);db.commit()
   return self.send(200,{'ok':True})
  if op=='rules':
   return self.send(200,self.run_rules(db,c,user))
  raise APIError(400,'Operação desconhecida.')
 def connector(self,db,c,query,body):
  import re
  scope=query['action']
  require(self.command==('POST' if scope=='inbound' else 'GET'),405,'Método inválido.')
  key=query.get('key','') if scope=='agenda_feed' else self.headers.get('Authorization','').removeprefix('Bearer ')
  require(re.fullmatch('[A-Za-z0-9_-]{43}',key),401,'Chave inválida.')
  ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/connect/1/'+key))
  c.execute("SELECT r.body,u.id,u.role,u.login FROM records r JOIN users u ON u.id=r.created_by WHERE r.id=%s AND r.base='jarvis_connect' AND r.kind='permission' AND r.status='active' AND u.active=TRUE",(ident,))
  user=c.fetchone();require(is_current_master(user),401,'Chave indisponível.')
  config=json.loads(user['body'])
  require(config['scope']==('agenda' if scope=='agenda_feed' else scope) and config['expires']>int(time.time()),403,'Chave expirada ou fora do escopo.')
  uid=user['id']
  if scope=='inbound':
   external=clean(body.get('external_id'),100);name=clean(body.get('name'),100);email=clean(body.get('email'),140);note=clean(body.get('note',''),800)
   require(external and name and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email),400,'Informe external_id, name e email.')
   day=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date().isoformat()
   doc=dict(type='reminder',category='agenda',source='ops-v1',title='Novo contato · '+name,due=day,text=email+'\n'+note,email=email)
   bucket=hashlib.sha256(('inbound:'+ident).encode()).hexdigest()
   c.execute('INSERT INTO login_attempts(bucket,attempts,window_start) VALUES(%s,1,UTC_TIMESTAMP()) ON DUPLICATE KEY UPDATE attempts=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 15 MINUTE),1,attempts+1),window_start=IF(window_start<DATE_SUB(UTC_TIMESTAMP(),INTERVAL 15 MINUTE),UTC_TIMESTAMP(),window_start)',(bucket,))
   c.execute('SELECT attempts FROM login_attempts WHERE bucket=%s',(bucket,));require(c.fetchone()['attempts']<=60,429,'Limite de registros atingido.')
   created=self.once(db,c,user,doc,'hook/'+ident+'/'+external)
   return self.send(200,{'created':created})
  c.execute("SELECT id,updated_at,body FROM records WHERE base='jarvis_desk' AND kind='desk_item' AND status='active' AND created_by=%s ORDER BY id",(uid,))
  lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Grupo Terrasan//Jarvis//PT','CALSCALE:GREGORIAN','X-WR-CALNAME:Jarvis']
  totals={};labels={'obra':'Obra','deal':'Negociação','contract':'Contrato','policy':'Apólice','agenda':'Lembrete','visit':'Visita','approval':'Revisão'}
  for row in c.fetchall():
   d=json.loads(row['body'])['value'];k=d.get('category')
   if d.get('source')!='ops-v1' or not isinstance(k,str) or k not in labels or d.get('closed'):continue
   if not d.get('due'):continue
   try:
    date=datetime.date.fromisoformat(d['due']);end=date+datetime.timedelta(days=1)
   except (TypeError,ValueError,OverflowError):continue
   totals[k]=totals.get(k,0)+1
   if scope=='agenda_feed':
    stamp=datetime.datetime.fromisoformat(str(row['updated_at'])).strftime('%Y%m%dT%H%M%SZ')
    event=hashlib.sha256((ident+row['id']).encode()).hexdigest()[:32]
    lines.extend(['BEGIN:VEVENT','UID:'+event+'@jarvis','DTSTAMP:'+stamp,'LAST-MODIFIED:'+stamp,'DTSTART;VALUE=DATE:'+date.strftime('%Y%m%d'),'DTEND;VALUE=DATE:'+end.strftime('%Y%m%d'),'SUMMARY:Jarvis - '+labels[k]+' '+event[:6],'CLASS:PRIVATE','END:VEVENT'])
  if scope=='totals':return self.send(200,{'scheduled':totals})
  raw=('\r\n'.join(lines+['END:VCALENDAR',''])).encode()
  self.send_response(200);self.send_header('Content-Type','text/calendar; charset=utf-8');self.send_header('Cache-Control','private, no-store');self.send_header('Referrer-Policy','no-referrer');self.send_header('Content-Length',str(len(raw)));self.end_headers();self.wfile.write(raw)
 def once(self,db,c,user,doc,tag):
  ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/job/'+str(user['id'])+'/'+tag))
  c.execute("SELECT id FROM records WHERE id=%s",(ident,))
  if c.fetchone():return False
  encoded=json.dumps(dict(value=doc,rev=str(uuid.uuid4())),ensure_ascii=False)
  try:
   db.begin()
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_desk','desk_item',%s,'active',%s,%s)",(ident,doc['title'],encoded,user['id']))
   self.audit(c,user,'job_created',ident);db.commit()
   return True
  except pymysql.err.IntegrityError as e:
   db.rollback()
   if e.args[0]!=1062:raise
   return False
 def run_rules(self,db,c,user):
  today=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date()
  c.execute("SELECT id FROM records WHERE base='jarvis_desk' AND kind='desk_item' AND created_by=%s AND status='active' AND title LIKE 'Regra · %%' LIMIT 1",(user['id'],))
  if not c.fetchone():return {'created':0,'existing':0,'more':False}
  c.execute("SELECT id,body FROM records WHERE base='jarvis_desk' AND kind='desk_item' AND created_by=%s AND status='active' ORDER BY id",(user['id'],))
  data=[(r['id'],json.loads(r['body'])['value']) for r in c.fetchall()]
  rules=[(i,v) for i,v in data if v.get('source')=='ops-v1' and v.get('category')=='rule' and v.get('enabled') is True]
  total=0;skipped=0
  for rid,rule in rules:
   days=rule.get('days');kind=rule.get('target')
   if not isinstance(days,int) or not -365<=days<=365 or kind not in ('deal','contract','policy','visit','obra'):continue
   for ident,d in data:
    if d.get('source')!='ops-v1' or d.get('category')!=kind or d.get('closed'):continue
    try:
     due=datetime.date.fromisoformat(d.get('date'))-datetime.timedelta(days=days)
    except (ValueError,TypeError,OverflowError):continue
    if not 0<=(today-due).days<=7:continue
    if total>=20:return {'created':total,'more':True,'existing':skipped}
    task=dict(source='ops-v1',category='agenda',type='reminder',due=due.isoformat(),title=(str(rule.get('task','Contato'))+' · '+str(d.get('title','')))[:150],text='Regra automática · '+str(rule.get('task',''))[:120]+'\n'+str(d.get('title',''))[:160],company=d.get('company'),origin=ident)
    if self.once(db,c,user,task,'rule/'+rid+'/'+ident+'/'+task['due']):total+=1
    else:skipped+=1
  return {'created':total,'existing':skipped,'more':False}
 def daily(self,db,c):
  secret=os.getenv('CRON_SECRET','')
  auth=self.headers.get('Authorization','')
  require(self.command=='GET' and auth.startswith('Bearer ') and len(auth)<12000,403,'Agendamento indisponível.')
  if not (len(secret)>=24 and hmac.compare_digest(auth,'Bearer '+secret)):
   try:
    import jwt
    raw=auth[7:]
    issuer='https://token.actions.githubusercontent.com'
    jwks=jwt.PyJWKClient(issuer+'/.well-known/jwks',timeout=5)
    key=jwks.get_signing_key_from_jwt(raw)
    claims=jwt.decode(raw,key.key,algorithms=['RS256'],audience='https://www.grupoterrasan.com.br/api/crm?action=daily',issuer=issuer,options={'require':['exp','iat','nbf','sub']})
    trusted=claims.get('repository_id')=='1081597828' and claims.get('repository_owner_id')=='238315320' and claims.get('workflow_ref')=='oterrasan/oterrasan-siteULTIMO/.github/workflows/jarvis-regras.yml@refs/heads/main' and claims.get('ref')=='refs/heads/main' and claims.get('event_name') in ('schedule','workflow_dispatch','push')
   except Exception:trusted=False
   require(trusted,403,'Agendamento indisponível.')
  c.execute("SELECT DISTINCT u.id,u.role,u.login FROM users u JOIN records r ON r.created_by=u.id WHERE u.active=TRUE AND u.role='admin' AND r.base='jarvis_desk' AND r.kind='desk_item' AND r.status='active'")
  for user in c.fetchall():
   if not is_current_master(user):continue
   self.run_rules(db,c,user)
   self.dispatch(db,c,user)
   ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/reminder/health/'+str(user['id'])))
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_connect','heartbeat','Agenda','active','{}',%s) ON DUPLICATE KEY UPDATE updated_at=UTC_TIMESTAMP()",(ident,user['id']))
  return self.send(200,{'ok':True})
 def customer_page(self,db,c,body,user=None):
  import re
  require(self.command=='POST',405,'Use POST.')
  op=clean(body.get('op'),24)
  now=int(time.time())
  if user:
   uid=user['id']
   if op=='list':
    c.execute("SELECT id,body FROM records WHERE base='jarvis_portal' AND kind='customer_page' AND created_by=%s ORDER BY updated_at DESC,id LIMIT 201",(uid,))
    pages=[]
    for r in c.fetchall():
     doc=json.loads(r['body']);doc.pop('codehash',None);pages.append(dict(id=r['id'],**doc))
    return self.send(200,{'items':pages[:200],'more':len(pages)>200})
   if op=='new':
    mode=clean(body.get('mode'),20);title=clean(body.get('title'),120);message=clean(body.get('message'),8000)
    require(mode in ('offer','form','signed') and title and message,400,'Informe título e conteúdo.')
    key=secrets.token_urlsafe(32);code=secrets.token_hex(6) if mode!='form' else ''
    ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/v1/'+key))
    theme=clean(body.get('theme','#126957'),7)
    require(re.fullmatch(r'#[0-9a-fA-F]{6}',theme),400,'Cor inválida.')
    doc=dict(theme=theme,button=clean(body.get('button',''),55),codehash=hashlib.sha256(code.encode()).hexdigest(),title=title,message=message,mode=mode,expires=now+30*86400,views=0,answers=[],digest=hashlib.sha256(message.encode()).hexdigest(),brand=clean(body.get('brand',''),80))
    db.begin()
    c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_portal','customer_page',%s,'active',%s,%s)",(ident,title,json.dumps(doc,ensure_ascii=False),uid))
    self.audit(c,user,'page_new',ident);db.commit()
    return self.send(200,dict(key=key,id=ident,code=code))
   require(op in ('revoke','retrieve','review'),400,'Operação inválida.')
   ident=clean(body.get('id'),36)
  else:
   key=clean(body.get('key'),64)
   require(re.fullmatch('[a-zA-Z0-9_-]{43}',key) and op in ('view','answer'),404,'Link inválido.')
   ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/v1/'+key))
  db.begin()
  c.execute("SELECT body,created_by FROM records WHERE id=%s AND base='jarvis_portal' AND kind='customer_page' FOR UPDATE",(ident,))
  row=c.fetchone()
  require(row and (not user or str(row['created_by'])==str(uid)),404,'Página indisponível.')
  doc=json.loads(row['body'])
  if user:
   if op in ('retrieve','review'):
    require(doc.get('mode')=='signed' and doc.get('answers'),404,'Nenhum arquivo recebido.')
    a=doc['answers'][0]
    if op=='retrieve':
     c.execute("SELECT content FROM crm_files WHERE base='jarvis_portal' AND kind='proposals' AND parent_id=%s AND id=%s AND created_by=%s",(ident,a['file'],uid))
     f=c.fetchone();require(f,404,'Anexo não encontrado.')
     self.audit(c,user,'review_download',ident);db.commit()
     return self.send(200,{'content':base64.b64encode(f['content']).decode()})
    require(body.get('confirmed') is True and body.get('file')==a['file'] and not a.get('reviewed'),409,'Confira o arquivo antes de confirmar.')
    a.update(reviewed=now,reviewer=str(uid))
    self.audit(c,user,'manual_check',ident)
   else:
    doc['revoked']=True
    self.audit(c,user,'page_revoke',ident)
  else:
   require(not doc.get('revoked') and doc['expires']>now,410,'Link expirado ou desativado.')
   if doc['mode'] in ('offer','signed'):
    code=clean(body.get('code',''),32).lower()
    require(hmac.compare_digest(doc['codehash'],hashlib.sha256(code.encode()).hexdigest()),403,'Informe o código da proposta.')
   if op=='view':
    doc.update(views=doc['views']+1,last=now)
   else:
    offer=doc['mode'] in ('offer','signed')
    require(len(doc['answers'])<(1 if offer else 40),409,'Respostas encerradas.')
    name=clean(body.get('name'),90);email=clean(body.get('email'),140)
    require(name and re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',email) and body.get('agree') is True,400,'Confira nome, e-mail e confirmação.')
    require(body.get('digest')==doc['digest'],409,'Reabra o conteúdo.')
    answer=dict(name=name,email=email,note=clean(body.get('note',''),350),at=now)
    if doc['mode']=='signed':
     attachment=body.get('pdf','')
     require(isinstance(attachment,str) and 10<len(attachment)<=1398104,413,'Selecione o PDF de até 1 MB.')
     fid=self.store_document(c,{'id':row['created_by']},'jarvis_portal','proposals',ident,{'filename':'documento-recebido.pdf','content':attachment})
     answer.update(file=fid,digest=doc['digest'])
    elif offer:answer.update(accepted=True,digest=doc['digest'])
    if answer['email'].casefold() not in [x['email'].casefold() for x in doc['answers']]:doc['answers'].append(answer)
  raw=json.dumps(doc,ensure_ascii=False)
  require(len(raw.encode())<56000,409,'Página sem espaço para respostas.')
  c.execute("UPDATE records SET body=%s,updated_at=UTC_TIMESTAMP() WHERE id=%s AND base='jarvis_portal' AND kind='customer_page'",(raw,ident))
  db.commit()
  return self.send(200,{k:doc.get(k) for k in ('title','message','mode','brand','digest','theme','button')} if op=='view' else {'ok':True})
 def scheduled(self,db,c,user,body):
  require(self.command=='POST' and is_current_master(user),403,'Acesso restrito.')
  uid=user['id'];op=clean(body.get('op'),24)
  ident=clean(body.get('id'),36)
  require(len(ident)==36,400,'Selecione um conteúdo salvo.')
  job=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/autopost/'+str(uid)+'/'+ident))
  db.begin()
  c.execute("SELECT body,status FROM records WHERE id=%s AND base='jarvis_desk' AND kind='desk_item' AND created_by=%s FOR UPDATE",(ident,uid))
  row=c.fetchone();require(row,404,'Conteúdo indisponível.')
  doc=json.loads(row['body']);v=doc['value']
  require(v.get('category')=='approval' and v.get('source')=='ops-v1',400,'Conteúdo inválido.')
  c.execute("SELECT status,body FROM records WHERE id=%s AND base='jarvis_queue' AND kind='post' AND created_by=%s FOR UPDATE",(job,uid))
  jobrow=c.fetchone();state=jobrow['status'] if jobrow else 'none'
  prev=json.loads(jobrow['body']) if jobrow else {}
  if op=='schedule':
   require(body.get('confirm') is True and state in ('none','cancelled') and v.get('state')==2 and doc['rev']==body.get('rev') and row['status']=='active',409,'Confira a aprovação e reabra o conteúdo.')
   channel=v.get('channel')
   require(channel in ('Instagram','LinkedIn'),400,'Canal indisponível.')
   net=channel.lower();label=clean(body.get('label'),150)
   accounts=self.social(c,user,{'op':'status'},internal=True)['accounts']
   require(accounts[net]['connected'] and accounts[net]['name']==label,409,'Confira a conta de destino.')
   text=clean(v.get('text'),2200 if net=='instagram' else 3000)
   require(text,400,'Texto obrigatório.')
   if net=='instagram':
    parsed=urlparse(clean(v.get('photo'),1600))
    require(parsed.scheme=='https' and parsed.hostname and not parsed.username and not parsed.password and parsed.path.lower().endswith(('.jpg','.jpeg')),400,'Informe uma imagem JPEG pública em HTTPS.')
   instant=datetime.datetime.fromisoformat(v['when'])
   require(instant.tzinfo is None,400,'Horário inválido.')
   ts=int(instant.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=-3))).timestamp())
   require(time.time()<ts<time.time()+366*86400,400,'Escolha uma data futura nos próximos 12 meses.')
   c.execute("SELECT id FROM records WHERE base='jarvis_connect' AND kind='heartbeat' AND created_by=%s AND updated_at>DATE_SUB(UTC_TIMESTAMP(),INTERVAL 26 HOUR) LIMIT 1",(uid,))
   require(c.fetchone(),409,'Verificação automática indisponível.')
   prev=dict(id=ident,rev=doc['rev'],due=ts,label=label,net=net)
   encoded=json.dumps(prev)
   if jobrow:c.execute("UPDATE records SET status='queued',body=%s WHERE id=%s",(encoded,job))
   else:c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_queue','post',%s,'queued',%s,%s)",(job,net,encoded,uid))
   state='queued';self.audit(c,user,'post_schedule',ident)
  elif op=='cancel':
   require(state=='queued',409,'A publicação já saiu da fila.')
   c.execute("UPDATE records SET status='cancelled' WHERE id=%s",(job,))
   state='cancelled';self.audit(c,user,'post_cancel',ident)
  else:require(op=='info',400,'Operação inválida.')
  db.commit()
  return self.send(200,dict(state=state,label=prev.get('label',''),due=prev.get('due')))
 def dispatch(self,db,c,user):
  uid=user['id']
  db.begin()
  c.execute("SELECT id,body FROM records WHERE base='jarvis_queue' AND kind='post' AND status='queued' AND created_by=%s AND CAST(JSON_UNQUOTE(JSON_EXTRACT(body,'$.due')) AS UNSIGNED)<=%s ORDER BY JSON_EXTRACT(body,'$.due'),id LIMIT 1 FOR UPDATE",(uid,int(time.time())))
  job=c.fetchone()
  if not job:db.commit();return
  j=json.loads(job['body'])
  c.execute("SELECT body FROM records WHERE id=%s AND base='jarvis_desk' AND kind='desk_item' AND status='active' AND created_by=%s FOR UPDATE",(j['id'],uid))
  r=c.fetchone();doc=json.loads(r['body']) if r else {}
  v=doc.get('value',{})
  valid=doc.get('rev')==j['rev'] and v.get('state')==2 and time.time()-j['due']<86400
  c.execute("UPDATE records SET status=%s WHERE id=%s",('processing' if valid else 'cancelled',job['id']))
  db.commit()
  if not valid:return
  try:
   result=self.social(c,user,dict(op='publish',net=j['net'],confirmed=True,label=j['label'],text=v['text'],image=v.get('photo','')),internal=True)
   j['published']=str(result['id']);state='sent'
  except Exception:
   state='check'
  c.execute("UPDATE records SET status=%s,body=%s WHERE id=%s AND status='processing'",(state,json.dumps(j),job['id']))
  self.audit(c,user,'post_'+state,j['id'])
 def social(self,c,user,body,internal=False):
  import re,http.client
  from urllib.parse import urlencode,quote
  require((self.command=='POST' or internal) and is_current_master(user),403,'Restrito ao titular.')
  uid=str(user['id'])
  config=json.loads(os.environ.get('JARVIS_SOCIAL_ACCOUNTS','{}')).get(uid,{})
  action=clean(body.get('op',''),40)
  link=action=='link_page'
  if link or not config.get('instagram'):
   import base64
   from cryptography.fernet import Fernet,InvalidToken
   key=hmac.new(os.environ['CRM_DB_PASSWORD'].encode(),('jarvis/instagram/v1/'+uid).encode(),hashlib.sha256).digest()
   vault=Fernet(base64.urlsafe_b64encode(key))
   slot=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/instagram/v1/'+uid))
   c.execute("SELECT body FROM records WHERE id=%s AND base='jarvis_social' AND kind='social_account' AND created_by=%s",(slot,uid))
   saved=c.fetchone()
   if link:
    require(not saved and not config.get('instagram'),409,'Instagram já conectado.')
    require(body.get('net')=='instagram' and isinstance(body.get('token'),str) and re.fullmatch('[a-zA-Z0-9_.-]{40,4096}',body['token']),400,'Autorização inválida.')
    config['instagram']=dict(account=body.get('account'),label='@oterrasan',token=body['token'],driver='facebook',version='v23.0')
   elif saved:
    try:config['instagram']=json.loads(vault.decrypt(saved['body'].encode()))
    except InvalidToken:raise APIError(409,'Reconecte o Instagram.')
  def configured(k):
   cfg=config.get(k) or {}
   return bool(cfg.get('token') and cfg.get('account') and cfg.get('label'))
  if action=='status':
   result={'accounts':{k:{'connected':configured(k),'name':config[k]['label'] if configured(k) else ''} for k in ('instagram','linkedin')}}
   return result if internal else self.send(200,result)
  net=clean(body.get('net',''),20)
  require(net in ('instagram','linkedin') and configured(net),409,'Conta não configurada no Jarvis.')
  cfg=config[net];ig=net=='instagram';account=cfg['account']
  require(isinstance(account,str) and (re.fullmatch(r'[0-9]+',account) if ig else re.fullmatch(r'urn:li:(person|organization):[A-Za-z0-9_-]+',account)),409,'Confira a conta configurada.')
  def graph(path,data=None):
   con=http.client.HTTPSConnection(('graph.facebook.com' if cfg.get('driver')=='facebook' else 'graph.instagram.com') if ig else 'api.linkedin.com',timeout=8)
   headers={'Authorization':'Bearer '+cfg['token'],'Accept':'application/json'}
   if not ig:headers.update({'LinkedIn-Version':cfg.get('version','202609'),'X-Restli-Protocol-Version':'2.0.0'})
   content=None
   if data is not None:
    content=json.dumps(data).encode()
    headers['Content-Type']='application/json'
   try:
    con.request('GET' if data is None else 'POST',('/'+cfg.get('version','v27.0')+'/' if ig else '/rest/')+path,body=content,headers=headers)
    res=con.getresponse();raw=res.read(1200000)
    require(200<=res.status<300,502,'A rede não confirmou a operação. Confira permissões, conteúdo e conta antes de tentar novamente.')
    return json.loads(raw) if raw else {'id':res.getheader('x-restli-id')}
   except (OSError,http.client.HTTPException,ValueError):raise APIError(502,'Sem confirmação da rede. Verifique a publicação antes de repetir.')
   finally:con.close()
  if link:
   page=graph('me?fields=instagram_business_account%7Bid,username%7D').get('instagram_business_account') or {}
   require(page.get('id')==account and page.get('username')=='oterrasan',403,'Perfil divergente.')
   graph(account+'/media?fields=id&limit=1')
   encrypted=vault.encrypt(json.dumps(cfg).encode()).decode()
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_social','social_account',%s,'active',%s,%s)",(slot,cfg['label'],encrypted,uid))
   self.audit(c,user,'instagram_connected',slot)
   return self.send(200,{'ok':True,'name':cfg['label']})
  def numeric(v):
   require(isinstance(v,str) and re.fullmatch('[0-9]{1,64}',v),400,'ID inválido.')
   return v
  def postid(v):
   if ig:return numeric(v)
   require(isinstance(v,str) and re.fullmatch('urn:li:(share|ugcPost|activity):[0-9]+',v),400,'ID inválido.')
   return quote(v,safe='')
  if action=='feed':
   resp=graph(account+'/media?fields=id,caption,permalink,timestamp&limit=20') if ig else graph('posts?q=author&author='+quote(account,safe='')+'&count=20&sortBy=LAST_MODIFIED')
   items=[dict(id=p['id'],text=p.get('caption') or p.get('commentary') or 'Publicação sem texto',date=p.get('timestamp') or p.get('createdAt')) for p in resp.get('data' if ig else 'elements',[])]
   return self.send(200,{'items':items})
  if action=='comments':
   p=postid(body.get('post'))
   response=graph(p+'/comments?fields=id,text,username,timestamp&limit=30' if ig else 'socialActions/'+p+'/comments?count=30')
   return self.send(200,{'items':[dict(id=v.get('id'),name=v.get('username') or v.get('actor'),text=v.get('text') if ig else (v.get('message') or {}).get('text')) for v in response.get('data' if ig else 'elements',[])]})
  if action=='inbox' and ig:
   response=graph(account+'/conversations?platform=instagram&fields=id,participants,messages.limit(5){message,from,created_time}&limit=15')
   return self.send(200,{'items':[{'name':m.get('from',{}).get('username'),'text':m.get('message'),'date':m.get('created_time')} for v in response.get('data',[]) for m in v.get('messages',{}).get('data',[])]})
  require(action in ('publish','reply') and body.get('confirmed') is True and body.get('label')==cfg['label'],400,'Revise o destino e confirme a operação.')
  text=clean(body.get('text',''),1000 if action=='reply' else (2200 if ig else 3000))
  require(text,400,'Texto obrigatório.')
  image=clean(body.get('image',''),1600)
  if ig and action=='publish':
   parsed=urlparse(image)
   require(parsed.scheme=='https' and parsed.hostname and not parsed.username and not parsed.password and parsed.path.lower().endswith(('.jpg','.jpeg')),400,'Use uma imagem JPEG pública em HTTPS.')
  if action=='reply':
   target=postid(body.get('post'))
   if ig:numeric(body.get('comment'))
  stamp=datetime.datetime.now(datetime.timezone.utc).date().isoformat()
  token=hashlib.sha256(json.dumps([uid,account,action,stamp,text,image if ig else '',body.get('post'),body.get('comment')]).encode()).hexdigest()
  ident=str(uuid.uuid5(uuid.NAMESPACE_URL,'jarvis/social/'+token))
  try:
   c.execute("INSERT INTO records(id,base,kind,title,status,body,created_by) VALUES(%s,'jarvis_social','social_send',%s,'pending','',%s)",(ident,net,uid))
  except pymysql.err.IntegrityError:raise APIError(409,'Este conteúdo já foi processado hoje. Confira a rede antes de tentar de novo.')
  if action=='reply':
   reply=graph(body['comment']+'/replies',{'message':text}) if ig else graph('socialActions/'+target+'/comments',{'actor':account,'object':body['post'],'message':{'text':text}})
  elif ig:
   container=graph(account+'/media',{'image_url':image,'caption':text})
   media=numeric(container.get('id'))
   import time as clock
   for attempt in range(4):
    state=graph(media+'?fields=status_code').get('status_code')
    if state!='IN_PROGRESS':break
    clock.sleep(1)
   require(state=='FINISHED',502,'Imagem não ficou pronta. Nada foi publicado.')
   reply=graph(account+'/media_publish',{'creation_id':media})
  else:
   reply=graph('posts',{'author':account,'commentary':text,'visibility':'PUBLIC','distribution':{'feedDistribution':'MAIN_FEED','targetEntities':[],'thirdPartyDistributionChannels':[]},'lifecycleState':'PUBLISHED','isReshareDisabledByAuthor':False})
  require(reply.get('id'),502,'Não houve confirmação com identificador. Verifique a rede.')
  c.execute("UPDATE records SET status='sent',body=%s WHERE id=%s AND base='jarvis_social'",(str(reply['id']),ident))
  self.audit(c,user,'social_'+action,ident)
  return {'id':reply['id']} if internal else self.send(200,{'ok':True,'id':reply['id']})
 def audit(self,c,user,action,entity):c.execute('INSERT INTO audit_log(user_id,action,entity) VALUES(%s,%s,%s)',(user['id'],action,entity[:100]))
 def users(self,c,user,body):
  require(self.command=='GET',403,'Acesso exclusivo do master. Novas contas estão suspensas.')
  require(user['role']=='admin',403,'Área restrita à administração.')
  if self.command=='GET':
   c.execute('SELECT id,login,name,role,bases,active FROM users WHERE id=%s',(user["id"],));return self.send(200,{'items':c.fetchall()})
  if self.command=='PATCH':
   ident=clean(body.get('id',''),36);role=body.get('role');bases=body.get('bases',[]);active=body.get('active')
   require(role in ROLES and isinstance(active,bool) and isinstance(bases,list) and (bases or role=='admin') and all(b in BASES for b in bases),400,'Confira perfil, áreas e situação do usuário.')
   require(ident!=user['id'],400,'Use outro master para alterar seu próprio perfil ou acesso.')
   c.execute('SELECT id FROM users WHERE id=%s',(ident,));require(c.fetchone(),404,'Usuário não encontrado.')
   c.execute('UPDATE users SET role=%s,bases=%s,active=%s WHERE id=%s',(role,json.dumps(bases),active,ident))
   c.execute('DELETE FROM sessions WHERE user_id=%s',(ident,))
   self.audit(c,user,'update_user_access',ident);return self.send(200,{'ok':True})
  require(self.command=='POST',405,'Método inválido.')
  login=clean(body.get('login',''),100);name=clean(body.get('name',''),200);password=clean(body.get('password',''),256);role=body.get('role');bases=body.get('bases',[])
  require(login and name and len(password)>=14 and role in ROLES and isinstance(bases,list) and (bases or role=='admin') and all(b in BASES for b in bases),400,'Informe nome, login, senha de pelo menos 14 caracteres, perfil e bases.')
  c.execute('SELECT id FROM users WHERE login=%s',(login,));require(not c.fetchone(),409,'Este login já existe.')
  c.execute('INSERT INTO users(id,login,name,password_hash,role,bases) VALUES(%s,%s,%s,%s,%s,%s)',(str(uuid.uuid4()),login,name,password_hash(password),role,json.dumps(bases)))
  self.audit(c,user,'create_user',login);return self.send(201,{'ok':True})
 def entities(self,c,user,base,table,query,body,part=None):
  area=base; base=AREA_SOURCE.get(area,area)
  ident=query.get('id','');iscompany=table=='companies'
  fields=['name','legal_name','city','state','document','phone','email','owner','sector'] if iscompany else ['name','role','phone','email']
  if self.command=='GET':
   if ident:
    if iscompany:ident=canonical_company(c,base,ident)
    c.execute('SELECT * FROM '+table+' WHERE base=%s AND id=%s',(base,ident));row=c.fetchone();require(row,404,'Cadastro não encontrado.');row['details']=unpack(row.pop('payload'))
    if iscompany:
     members=company_members(c,base,ident)
     c.execute('SELECT p.id,p.name,p.role,p.phone,p.email,p.payload FROM company_contacts l JOIN contacts p ON p.base=l.base AND p.id=l.contact_id WHERE l.base=%s AND l.company_id IN ('+','.join(['%s']*len(members))+') ORDER BY p.name',[base]+members);row['contacts']=list({r['id']:r for r in c.fetchall()}.values())
     for contact in row['contacts']:
      contact_details=unpack(contact.pop('payload'))
      contact['phone2']=contact_details.get('telefone_2','')
      contact['instagram']=contact_details.get('instagram','')
      contact['linkedin']=valid_linkedin_url(contact_details.get('linkedin',''))
      contact['contato_comercial']=str(contact_details.get('contato_comercial') or '').strip()
      contact['validacao']=str(contact_details.get('validacao') or '').strip()
      contact['validado_por']=str(contact_details.get('validado_por') or '').strip()
     c.execute('SELECT p.* FROM company_alias a JOIN companies p ON p.base=a.base AND p.id=a.source_id WHERE a.base=%s AND a.target_id=%s ORDER BY p.name',(base,ident));row['merged_companies']=c.fetchall()
     if is_current_master(user):self.family_profile(c,base,ident,row)
     for merged in row['merged_companies']:
      merged['details']=unpack(merged.pop('payload'));merged['details'].pop('raw',None)
    else:
     c.execute('SELECT DISTINCT p.id,p.name,p.city,p.state FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id JOIN companies p ON p.base=l.base AND p.id=COALESCE(a.target_id,l.company_id) WHERE l.base=%s AND l.contact_id=%s',(base,ident));row['companies']=c.fetchall()
     row['phone2']=row['details'].get('telefone_2','')
    if area in AREA_SOURCE and iscompany:
     c.execute('SELECT owner_name,source_kind,snapshot_at FROM company_area WHERE area=%s AND source_base=%s AND company_id=%s',(area,base,ident));assignment=c.fetchone()
     row['owner']=assignment['owner_name'] if assignment else 'Não identificado na extração'
     row['owner_source']=assignment['source_kind'] if assignment else None
     row['owner_snapshot_at']=assignment['snapshot_at'] if assignment else None
     row['details']['responsavel']=row['owner']
    if iscompany and is_current_master(user):
     row['previous_owner']=row.get('owner')
     row.update(owner=user['name'],owner_source='master',owner_snapshot_at=None)
     row['details']['responsavel']=user['name']
    if user['role']!='admin':
     row['details'].pop('raw',None)
    row['area']=area
    return self.send(200,row)
   offset=pagination(query);q=clean(query.get('q',''),100).strip();where='base=%s';args=[base]
   if iscompany:where+=' AND NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=companies.base AND ca.source_id=companies.id)'
   visibility=query.get('visibility','active')
   require(visibility in ('all','active','inactive'),400,'Filtro inválido.')
   if iscompany and visibility!='all':
    where+=(' AND (' if visibility=='inactive' else ' AND NOT (')+inactive_sql('companies')+')'
   review_base='review_'+base
   scope=query.get('scope','all') if iscompany and query.get('suggest')!='1' else 'all'
   require(scope in ('clean','review','all'),400,'Filtro de empresas inválido.')
   if iscompany:
    groups=self.families(c)
    hide=[];promote=[]
    if groups:
     c.execute("SELECT base,company_id FROM records WHERE base IN ('review_construtoras','review_fornecedores') AND kind='company_review'")
     review={(r['base'][7:],r['company_id']) for r in c.fetchall()}
     for (src,i),group in groups.items():
      if src!=base:continue
      members=group if part is not None and not query.get("package") else [x for x in group if x[0]==src]
      if members[0]!=(src,i):hide.append(i)
      elif (src,i) in review and any(k not in review for k in members):promote.append(i)
     if hide:
      where+=' AND id NOT IN ('+','.join(['%s']*len(hide))+')';args+=hide
   if scope!='all':
    test="EXISTS (SELECT 1 FROM records rv WHERE rv.base=%s AND rv.kind='company_review' AND rv.company_id=companies.id)"
    args.append(review_base)
    if promote:
     test+=' AND id NOT IN ('+','.join(['%s']*len(promote))+')';args+=promote
    where+=(' AND NOT (' if scope=='clean' else ' AND (')+test+')'
   if q:
    search_fields=['name','legal_name','document','email','phone'] if iscompany else ['name','email','phone']
    whole_phone=phone_digits(q) if ' ' in q else ''
    if whole_phone:
     where+=" AND REGEXP_REPLACE(phone,'[^0-9]','') LIKE %s";args.append('%'+whole_phone+'%')
    else:
     for token in q.split(None,7):
      pattern='%'+token.replace('!','!!').replace('%','!%').replace('_','!_')+'%'
      token_digits=phone_digits(token)
      predicate=' OR '.join(f+" LIKE %s ESCAPE '!'" for f in search_fields);args.extend([pattern]*len(search_fields))
      if token_digits:
       predicate+=" OR REGEXP_REPLACE(phone,'[^0-9]','') LIKE %s";args.append('%'+token_digits+'%')
      if iscompany:
       predicate+=" OR EXISTS (SELECT 1 FROM company_alias ca JOIN companies old ON old.base=ca.base AND old.id=ca.source_id WHERE ca.base=companies.base AND ca.target_id=companies.id AND ("+' OR '.join('old.'+f+" LIKE %s ESCAPE '!'" for f in search_fields)+'))';args.extend([pattern]*len(search_fields))
      else:
       predicate+=" OR EXISTS (SELECT 1 FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id JOIN companies p ON p.base=l.base AND p.id=COALESCE(a.target_id,l.company_id) WHERE l.base=contacts.base AND l.contact_id=contacts.id AND (p.name LIKE %s ESCAPE '!' OR p.legal_name LIKE %s ESCAPE '!'))";args.extend([pattern,pattern])
      where+=' AND ('+predicate+')'
   if iscompany and query.get('state'):where+=' AND state=%s';args.append(clean(query['state'],32))
   if iscompany and is_current_master(user) and query.get('owner'):
    if clean(query['owner'],255).strip().casefold() not in user['name'].casefold():where+=' AND 1=0'
   elif iscompany and query.get('owner'):
    owner=clean(query['owner'],255)
    if area in AREA_SOURCE:
     where+=' AND EXISTS (SELECT 1 FROM company_area ca WHERE ca.area=%s AND ca.source_base=companies.base AND ca.company_id=companies.id AND ca.owner_name=%s)';args.extend([area,owner])
    else:where+=' AND owner=%s';args.append(owner)
   if iscompany and query.get('summary')=='1':
    c.execute('SELECT COUNT(*) total FROM companies WHERE '+where,args)
    return self.send(200,{'total':c.fetchone()['total'],'owner':user['name']})
   if not iscompany and query.get('letter'):
    letter=clean(query['letter'],1).upper()
    require(len(letter)==1 and letter in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ',400,'Índice inválido.')
    where+=" AND EXISTS (SELECT 1 FROM company_contacts lc LEFT JOIN company_alias ac ON ac.base=lc.base AND ac.source_id=lc.company_id JOIN companies pc ON pc.base=lc.base AND pc.id=COALESCE(ac.target_id,lc.company_id) WHERE lc.base=contacts.base AND lc.contact_id=contacts.id AND UPPER(LEFT(TRIM(pc.name),1))=%s)"
    args.append(letter)
   if not iscompany and query.get('unlinked')=='1':where+=' AND NOT EXISTS (SELECT 1 FROM company_contacts l WHERE l.base=contacts.base AND l.contact_id=contacts.id)'
   limit=8 if query.get('suggest')=='1' else 50
   listing=table
   if not iscompany:
    primary_company=("SELECT l.contact_id pcid,MIN(IF("+inactive_sql('p')+",NULL,p.name)) pcname,MIN(p.id) pcid_company,MIN(IF("+inactive_sql('p')+",1,0)) only_inactive FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id JOIN companies p ON p.base=l.base AND p.id=COALESCE(a.target_id,l.company_id) WHERE l.base=%s GROUP BY l.contact_id")
    listing+=' LEFT JOIN ('+primary_company+') pc ON pc.pcid=contacts.id'
    args.insert(0,base)
    if visibility!='all':
     where+=(' AND (' if visibility=='inactive' else ' AND NOT (')+inactive_sql('contacts','role')+' OR COALESCE(pc.only_inactive,0)=1)'
   meta={}
   if part=='count':
    c.execute('SELECT COUNT(*) total FROM '+listing+' WHERE '+where,args);return c.fetchone()['total']
   if part is not None:offset,limit=part
   elif query.get('suggest')!='1':
    c.execute('SELECT COUNT(*) total FROM '+listing+' WHERE '+where,args);meta=page_window(query,c.fetchone()['total'],limit);offset=meta['offset']
   select_fields='id,'+','.join(fields)+(',payload' if not iscompany or query.get('suggest')!='1' else '')
   grouped_contacts=not iscompany and query.get('unlinked')!='1' and query.get('suggest')!='1' and (not q or query.get('grouped')=='1')
   if grouped_contacts:

    c.execute('SELECT '+select_fields+' FROM '+listing+' WHERE '+where+" ORDER BY (pc.pcname IS NULL),pc.pcname,pc.pcid_company,(TRIM(COALESCE(name,''))=''),name,id LIMIT %s OFFSET %s",tuple(args+[limit+1,offset]));rows=c.fetchall()
   else:
    c.execute('SELECT '+select_fields+' FROM '+listing+' WHERE '+where+" ORDER BY (TRIM(COALESCE(name,''))=''),name,id LIMIT %s OFFSET %s",tuple(args+[limit+1,offset]));rows=c.fetchall()
   if not iscompany:
    for row in rows:row['phone2']=unpack(row.pop('payload')).get('telefone_2','')
   if iscompany and query.get('suggest')!='1':
    for row in rows:
     raw=row.pop('payload',None)
     original=unpack(raw) if raw else {}
     name=row.get('name') or ''
     fallback=original.get('empresa_id_legado') and not str(original.get('nome_fantasia') or '').strip() and name in (original.get('razao_social'),original.get('nome_lista'))
     row['trade_name']='' if fallback else name
   if iscompany and is_current_master(user):
    for row in rows:row.update(owner=user['name'],owner_source='master',owner_snapshot_at=None)
   elif area in AREA_SOURCE and iscompany and rows:
    c.execute('SELECT company_id,owner_name,source_kind,snapshot_at FROM company_area WHERE area=%s AND source_base=%s AND company_id IN ('+','.join(['%s']*len(rows))+')',(area,base,*[r['id'] for r in rows]));owners={r['company_id']:r for r in c.fetchall()}
    for row in rows:
     assignment=owners.get(row['id'],{})
     row.update(owner=assignment.get('owner_name','Não identificado na extração'),owner_source=assignment.get('source_kind'),owner_snapshot_at=assignment.get('snapshot_at'))
   if iscompany and rows:
    ids=[r['id'] for r in rows];marks=','.join(['%s']*len(ids))
    if scope!='clean' and query.get('suggest')!='1':
     c.execute("SELECT company_id,title FROM records WHERE base=%s AND kind='company_review' AND company_id IN ("+marks+")",[review_base,*ids])
     reasons={r['company_id']:r['title'] for r in c.fetchall()}
     for row in rows:row['review_reason']=reasons.get(row['id'],'')
    c.execute('SELECT COALESCE(a.target_id,l.company_id) company_id,COUNT(DISTINCT p.id) total FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id JOIN contacts p ON p.base=l.base AND p.id=l.contact_id WHERE l.base=%s AND l.company_id IN (SELECT source_id FROM company_alias WHERE base=%s AND target_id IN ('+marks+') UNION SELECT id FROM companies WHERE base=%s AND id IN ('+marks+')) GROUP BY COALESCE(a.target_id,l.company_id)',[base,base]+ids+[base]+ids);counts={r['company_id']:r['total'] for r in c.fetchall()}
    for row in rows:row['contact_count']=counts.get(row['id'],0)
    batch=[(r,groups[base,r['id']]) for r in rows if (base,r['id']) in groups]
    if batch:
     lookup={}
     for src in ('construtoras','fornecedores'):
      ids=list({i for r,g in batch for a,i in g if a==src})
      if not ids:continue
      c.execute("SELECT company_id,contact_id FROM company_contacts WHERE base=%s AND company_id IN ("+','.join(['%s']*len(ids))+")",[src]+ids)
      for l in c.fetchall():lookup.setdefault((src,l['company_id']),set()).add((src,l['contact_id']))
     for r,g in batch:
      r['contact_count']=len(set().union(*(lookup.get(k,set()) for k in g)))
      r['family_size']=len(g)
      r['both_sources']=len({a for a,i in g})>1
      if r['id'] in promote:r['review_reason']=''
   if not iscompany and rows:
    ids=[r['id'] for r in rows];c.execute('SELECT DISTINCT l.contact_id,p.id,p.name,p.state FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id JOIN companies p ON p.base=l.base AND p.id=COALESCE(a.target_id,l.company_id) WHERE l.base=%s AND l.contact_id IN ('+','.join(['%s']*len(ids))+')'+(' AND NOT ('+inactive_sql('p')+')' if visibility=='active' else '')+' ORDER BY p.name,p.id',[base]+ids);linked={}
    for link in c.fetchall():linked.setdefault(link['contact_id'],[]).append({'id':link['id'],'name':link['name'],'state':link['state']})
    if linked and query.get('grouped')=='1':
     families=self.families(c) if is_current_master(user) else {}
     cards=[p for values in linked.values() for p in values]
     members={p['id']:families.get((base,p['id']),[(base,p['id'])]) for p in cards}
     sources={}
     for group in members.values():
      for src,ident in group:sources.setdefault(src,set()).add(ident)
     totals={}
     for src,keys in sources.items():
      marks=','.join(['%s']*len(keys))
      c.execute("SELECT source_id,target_id FROM company_alias WHERE base=%s AND target_id IN ("+marks+")",[src]+sorted(keys))
      aliases={a['source_id']:a['target_id'] for a in c.fetchall()}
      ids=sorted(keys|set(aliases))
      c.execute("SELECT company_id,contact_id FROM company_contacts WHERE base=%s AND company_id IN ("+','.join(['%s']*len(ids))+")",[src]+ids)
      for item in c.fetchall():
       cid=item['company_id']
       totals.setdefault((src,aliases.get(cid,cid)),set()).add((src,item['contact_id']))
     for p in cards:
      group=members[p['id']]
      p['both_sources']=len({a for a,i in group})>1
      p['links_total']=len(set().union(*(totals.get(key,set()) for key in group)))
    for row in rows:row['companies']=linked.get(row['id'],[])
   if part is not None:return rows[:limit]
   return self.send(200,{'items':rows[:limit],'has_more':len(rows)>limit,'offset':offset,'limit':limit,**meta})
  require(self.command in {'POST','PATCH'},405,'Método inválido.')
  require(user['role']=='admin',403,'Somente o master pode alterar cadastros compartilhados. Atendimentos podem ser registrados na sua área.')
  profiles={k:social_url(k,body[k]) for k in ('instagram','linkedin') if k in body}
  def flimit(f):return 10000 if f=='legal_name' else (500 if f in {'name','email','role'} else (32 if f=='state' else 100 if f=='document' else 255))
  if self.command=='POST':require(body.get('name'),400,'Informe o nome.')
  elif 'name' in body:require(clean(body['name'],flimit('name')),400,'Informe o nome.')
  c.connection.begin();existing=None
  if self.command=='PATCH':
   if iscompany:ident=canonical_company(c,base,ident)
   require(ident,400,'Informe o cadastro.');c.execute('SELECT * FROM '+table+' WHERE base=%s AND id=%s FOR UPDATE',(base,ident));existing=c.fetchone();require(existing,404,'Cadastro não encontrado.')
   original=body.get('original') if isinstance(body.get('original'),dict) else {}
   conflicts=[f for f in fields if f!='owner' and f in body and f in original and str(original[f] or '')!=str(existing.get(f) or '')]
   if not iscompany and 'phone2' in body and 'phone2' in original:
    existing_payload=unpack(existing['payload']) if existing.get('payload') else {}
    if str(original['phone2'] or '')!=str(existing_payload.get('telefone_2') or ''):conflicts.append('phone2')
   if 'owner' in body and 'owner' in original:
    if area in AREA_SOURCE and iscompany:
     c.execute('SELECT owner_name FROM company_area WHERE area=%s AND source_base=%s AND company_id=%s FOR UPDATE',(area,base,ident));owner_row=c.fetchone();current_owner=owner_row['owner_name'] if owner_row else 'Não identificado na extração'
    else:current_owner=existing.get('owner')
    if str(original['owner'] or '')!=str(current_owner or ''):conflicts.append('owner')
   require(not conflicts,409,'Conflito: '+', '.join(conflicts)+' foi alterado por outro usuário enquanto você editava. Recarregue a ficha antes de salvar.')
   writable=[f for f in fields if not (f=='owner' and area in AREA_SOURCE and iscompany)]
   sets=[f for f in writable if f in body];values=[clean(body[f],flimit(f)) for f in sets]
   if sets:c.execute('UPDATE '+table+' SET '+','.join(f+'=%s' for f in sets)+' WHERE base=%s AND id=%s',values+[base,ident])
   if profiles or (not iscompany and 'phone2' in body):
    current_payload=unpack(existing['payload']) if existing.get('payload') else {}
    for key,value in profiles.items():
     require(key in original and (original[key] or '')==(current_payload.get(key) or ''),409,'Perfil alterado. Reabra a ficha antes de editar.')
     current_payload[key]=value
    if not iscompany and 'phone2' in body:current_payload['telefone_2']=clean(body['phone2'],255)
    c.execute('UPDATE '+table+' SET payload=%s WHERE base=%s AND id=%s',(pack(current_payload),base,ident))
   if area in AREA_SOURCE and iscompany and 'owner' in body:
    c.execute("INSERT INTO company_area(area,source_base,company_id,owner_name,source_kind,snapshot_at) VALUES(%s,%s,%s,%s,'manual',UTC_TIMESTAMP()) ON DUPLICATE KEY UPDATE owner_name=VALUES(owner_name),source_kind='manual',snapshot_at=UTC_TIMESTAMP()",(area,base,ident,clean(body['owner'],255)))
  else:
   values={f:clean(body.get(f,''),flimit(f)) for f in fields}
   if iscompany and is_current_master(user):values['owner']=user['name']
   area_owner=values.get('owner','')
   if area in AREA_SOURCE and iscompany:fields.remove('owner');values.pop('owner')
   company_id=None
   if not iscompany and body.get('company_id'):
    company_id=canonical_company(c,base,clean(body['company_id'],64));c.execute('SELECT id FROM companies WHERE base=%s AND id=%s',(base,company_id));require(c.fetchone(),400,'Empresa não encontrada.')
   initial_payload={'created_in':'Jarvis',**profiles}
   if not iscompany and body.get('phone2'):initial_payload['telefone_2']=clean(body['phone2'],255)
   ident='new-'+str(uuid.uuid4());c.execute('INSERT INTO '+table+' (base,id,'+','.join(fields)+',payload) VALUES('+','.join(['%s']*(len(fields)+3))+')',(base,ident,*values.values(),pack(initial_payload)))
   if company_id:
    c.execute('INSERT INTO company_contacts(base,company_id,contact_id) VALUES(%s,%s,%s)',(base,company_id,ident))
   if area in AREA_SOURCE and iscompany:
    c.execute("INSERT INTO company_area(area,source_base,company_id,owner_name,source_kind,snapshot_at) VALUES(%s,%s,%s,%s,'manual',UTC_TIMESTAMP()) ON DUPLICATE KEY UPDATE owner_name=VALUES(owner_name),source_kind='manual',snapshot_at=UTC_TIMESTAMP()",(area,base,ident,area_owner))
  self.audit(c,user,'save_'+table,area+':'+ident);c.connection.commit();return self.send(200,{'ok':True,'id':ident,'profiles':profiles})
 def families(self,c):
  if hasattr(self,'_links'):return self._links
  c.execute("SELECT base,company_id,title,body FROM records WHERE base IN ('identity_construtoras','identity_fornecedores') AND kind='company_identity' ORDER BY title,body")
  groups={}
  for r in c.fetchall():groups.setdefault(r['title'],[]).append((r['base'][9:],r['company_id']))
  self._links={member:group for group in groups.values() for member in group}
  return self._links

 def linked_activity(self,c,user,base,q):
  require(self.command=='GET' and is_current_master(user),403,'Restrito.')
  src=AREA_SOURCE.get(base,base);key=(src,clean(q.get('id',''),64))
  group=self.families(c).get(key)
  require(group,404,'Ficha não encontrada.')
  clauses=[];args=[]
  for a,i in group:
   areas=[s for s in user['bases'] if AREA_SOURCE.get(s,s)==a]
   if not areas:continue
   clauses.append('(base IN ('+','.join(['%s']*len(areas))+') AND company_id=%s)');args.extend(areas+[i])
  require(clauses,403,'Área inacessível.')
  where='('+' OR '.join(clauses)+')'
  kind=q.get('kind','')
  if kind:
   require(kind in KINDS,400,'Tipo inválido.');where+=' AND kind=%s';args.append(kind)
  if q.get('q'):
   term='%'+clean(q['q'],100)+'%';where+=' AND (title LIKE %s OR body LIKE %s)';args.extend([term,term])
  c.execute("SELECT kind,COUNT(*) n FROM records WHERE "+where+' GROUP BY kind',args)
  counts={r['kind']:r['n'] for r in c.fetchall()}
  window=page_window(q,sum(counts.values()),20)
  c.execute("SELECT id,base,kind,company_id,title,status,amount,due_date,updated_at,LEFT(body,280) preview FROM records WHERE "+where+" ORDER BY updated_at DESC,id LIMIT 20 OFFSET %s",args+[window['offset']])
  items=c.fetchall()
  return self.send(200,{'items':items,'counts':counts,**window})

 def family_profile(self,c,base,ident,row):
  group=self.families(c).get((base,ident))
  if not group:return
  row['family']=[]
  contacts=[]
  for src,i in group:
   c.execute("SELECT id,name,legal_name,document,phone,email,city,state,sector FROM companies WHERE base=%s AND id=%s",(src,i))
   member=c.fetchone()
   member['origin_area']='construcompras' if src=='construtoras' else 'marketing_online'
   member['source']=src
   row['family'].append(member)
   if src==base and i==ident:people=row['contacts']
   else:
    c.execute("SELECT p.id,p.name,p.role,p.email,p.phone,p.payload FROM company_contacts l JOIN contacts p ON p.base=l.base AND p.id=l.contact_id WHERE l.base=%s AND l.company_id=%s ORDER BY p.name",[src,i])
    people=c.fetchall()
    for p in people:
     meta=unpack(p.pop('payload')) or {}
     p.update(phone2=meta.get('telefone_2',''),instagram=meta.get('instagram',''),linkedin=valid_linkedin_url(meta.get('linkedin','')),contato_comercial=meta.get('contato_comercial',''),validacao=meta.get('validacao',''),validado_por=meta.get('validado_por',''))
   for p in people:
    p.update(original_company=i,origin_area=member['origin_area'],linked_source=not(src==base and i==ident))
    contacts.append(p)
  row['contacts']=list({(AREA_SOURCE[p['origin_area']],p['id']):p for p in reversed(contacts)}.values())[::-1]
 def consolidated(self,c,user,query):
  table=query.get('list')
  require(self.command=='GET' and is_current_master(user) and table in ('records','companies','contacts') and not any(query.get(k) for k in ('id','company_id','suggest','summary')),400,'Listagem inválida.')
  areas=[a for a in AREA_SOURCE if a in user['bases']]
  if query.get('package'):
   require(query['package'] in areas,403,'Origem inválida.')
   areas=[a for a in areas if AREA_SOURCE[a]==AREA_SOURCE[query['package']]]
  if table!='records':
   areas=[next(a for a in areas if AREA_SOURCE[a]==src) for src in dict.fromkeys(AREA_SOURCE[a] for a in areas)]
  def call(a,part):
   if table=='records':return self.records(c,user,a,query,{},part)
   return self.entities(c,user,a,table,query,{},part)
  sizes=[(a,call(a,'count')) for a in areas]
  total=sum(n for _,n in sizes);meta=page_window(query,total,50)
  skip=meta['offset'];items=[]
  for a,n in sizes:
   if skip>=n:skip-=n;continue
   batch=call(a,(skip,50-len(items)))
   for r in batch:r['origin_area']=a
   items.extend(batch);skip=0
   if len(items)>=50:break
  return self.send(200,{'items':items,'has_more':meta['offset']+len(items)<total,'limit':50,**meta})

 def hub(self,c,user,base,q):
  require(self.command=='GET' and is_current_master(user),403,'Acesso restrito.')
  mode=q.get('mode','home')
  allowed=[a for a in AREA_SOURCE if a in user['bases']]
  if q.get('area'):
   require(q['area'] in allowed,403,'Área inválida.');allowed=[a for a in allowed if AREA_SOURCE[a]==AREA_SOURCE[q['area']]]
  if mode=='profile':
   source=AREA_SOURCE.get(base,base)
   allowed=[a for a in allowed if AREA_SOURCE[a]==source]
  require(allowed,403,'Sem áreas disponíveis.')
  sources=list(dict.fromkeys(AREA_SOURCE[a] for a in allowed))
  marks=lambda a:','.join(['%s']*len(a))
  area='base IN ('+marks(allowed)+')'
  today=(datetime.datetime.now(datetime.timezone.utc)-datetime.timedelta(hours=3)).date().isoformat()
  active="status NOT IN ('Concluído','Concluída','Arquivado','Cancelado','Contratado','Perdido','Descartado','Importado')"
  def rows(sql,args=()):
   c.execute(sql,args);return list(c.fetchall())
  def send(**kw):return self.send(200,kw)
  def label(items):
   for source in sources:
    group=[r for r in items if AREA_SOURCE.get(r['base'])==source and r.get('company_id')]
    ids=list({r['company_id'] for r in group})
    if not ids:continue
    names={r['id']:r['n'] for r in rows("SELECT id,COALESCE(NULLIF(name,''),legal_name) n FROM companies WHERE base=%s AND id IN ("+marks(ids)+")",[source]+ids)}
    for r in group:r['company_name']=names.get(r['company_id'],'')
   return items
  if mode=='pulse':
   days=int(q.get('days','30')) if q.get('days') in ('7','30','90','365') else 30
   start=(datetime.date.fromisoformat(today)-datetime.timedelta(days=days-1)).isoformat()
   until=(datetime.date.fromisoformat(today)+datetime.timedelta(days=7)).isoformat()
   recent=label(rows("SELECT base,id,kind,company_id,title,updated_at FROM records WHERE "+area+" AND kind='notes' AND status NOT IN ('Arquivado','Importado') ORDER BY updated_at DESC LIMIT 5",allowed))
   due=label(rows("SELECT base,id,kind,company_id,title,due_date FROM records WHERE "+area+" AND kind='proposals' AND "+active+" AND due_date BETWEEN %s AND %s ORDER BY due_date LIMIT 6",allowed+[today,until]))
   activity=rows("SELECT LEFT(updated_at,10) day,kind,status,COUNT(*) n,SUM(amount) v FROM records WHERE "+area+" AND kind IN ('notes','tasks','opportunities','proposals') AND updated_at>=%s AND updated_at<DATE_ADD(%s,INTERVAL 1 DAY) AND status NOT IN ('Importado','Arquivado') GROUP BY LEFT(updated_at,10),kind,status",allowed+[start,today])
   revenue=rows("SELECT due_date day,COUNT(*) n,SUM(amount) v FROM records WHERE "+area+" AND kind='invoices' AND status='Concluído' AND due_date BETWEEN %s AND %s GROUP BY due_date",allowed+[start,today])
   where='p.base IN ('+marks(sources)+') AND NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=p.base AND ca.source_id=p.id)'
   args=sources[:]
   where+=' AND NOT ('+inactive_sql('p')+')'
   groups=self.families(c)
   for src in sources:
    skip=[i for (a,i),g in groups.items() if a==src and (a,i)!=next(k for k in g if k[0] in sources)]
    if skip:
     where+=' AND (p.base<>%s OR p.id NOT IN ('+marks(skip)+'))';args.extend([src]+skip)
   sectors=rows("SELECT LEFT(TRIM(p.sector),55) sector,COUNT(*) n FROM companies p WHERE "+where+" AND TRIM(p.sector)<>'' GROUP BY LEFT(TRIM(p.sector),55) ORDER BY n DESC LIMIT 6",args)
   return send(today=today,start=start,recent=recent,due=due,activity=activity,revenue=revenue,sectors=sectors)
  if mode=='home':
   totals=rows("SELECT kind,status,COUNT(*) n,SUM(amount) v FROM records WHERE "+area+" AND kind IN ('opportunities','proposals','invoices') GROUP BY kind,status",allowed)
   counts=rows("SELECT SUM(due_date=%s) today,SUM(due_date<%s) late,SUM(due_date>%s) future FROM records WHERE "+area+" AND kind IN ('tasks','notes') AND due_date<>'' AND "+active,[today,today,today]+allowed)[0]
   op={"today":"=","late":"<","future":">"}.get(q.get("period"))
   period=" AND due_date"+op+"%s" if op else ""
   if q.get('period')=='briefing':
    parts=[];params=[]
    for comparator in ('=','<','>'):
     parts.append("(SELECT base,id,kind,title,due_date,company_id FROM records WHERE "+area+" AND kind IN ('tasks','notes') AND due_date<>'' AND "+active+" AND due_date"+comparator+"%s ORDER BY due_date,id LIMIT 5)")
     params.extend(allowed+[today])
    agenda=rows(' UNION ALL '.join(parts),params)
    reminders=[]
    for doc in rows("SELECT title,JSON_UNQUOTE(JSON_EXTRACT(body,'$.value.due')) AS due FROM records WHERE base='jarvis_desk' AND kind='desk_item' AND created_by=%s AND status='active' AND JSON_UNQUOTE(JSON_EXTRACT(body,'$.value.due')) BETWEEN '2000-01-01' AND %s ORDER BY due,id LIMIT 10",[user['id'],today]):
     due=doc['due']
     if isinstance(due,str) and '2000-01-01'<=due<=today:reminders.append({'title':doc['title'],'due':due})
    reminders=sorted(reminders,key=lambda x:x['due'])[:10]
    return send(counts=counts,totals=totals,agenda=label(agenda),today=today,billing=[],more=False,reminders=reminders)
   agenda=rows("SELECT base,id,kind,title,due_date,company_id FROM records WHERE "+area+" AND kind IN ('tasks','notes') AND due_date<>'' AND "+active+period+" ORDER BY due_date,id LIMIT 501",allowed+([today] if op else []))
   billing=rows("SELECT id,base,title,amount,due_date,status FROM records WHERE "+area+" AND kind='invoices' ORDER BY updated_at DESC LIMIT 100",allowed)
   return send(counts=counts,billing=billing,totals=totals,agenda=label(agenda[:500]),more=len(agenda)>500,today=today)
  if mode in ('sales','performance'):
   where="r.base IN ("+marks(allowed)+") AND r.kind IN ('opportunities','proposals')"
   args=allowed[:]
   if mode=='performance':where+=" AND o.record_id IS NOT NULL"
   if mode=='sales':
    if q.get('group') in ('proposals','opportunities'):
     where+=" AND r.kind=%s AND r.status NOT IN ('Contratado','Concluída')";args.append(q['group'])
    where+=" AND r.status NOT IN ('Arquivado','Perdido','Cancelado','Descartado','Importado','Concluído')"
    if q.get('q'):
     where+=" AND r.title LIKE %s";args.append('%'+clean(q['q'],100)+'%')
   position=pagination(q)
   page_size=150 if mode=='sales' else 2000
   data=rows("SELECT r.id,r.base,r.kind,r.company_id,r.title,r.status,r.amount,r.due_date,o.stage,o.payload FROM records r LEFT JOIN record_operations o ON o.record_id=r.id AND o.base=r.base WHERE "+where+" ORDER BY (r.status='Contratado'),r.updated_at DESC,r.id LIMIT %s OFFSET %s",args+[page_size+1,position])
   products={(p['base'],p['id']):p['title'] for p in rows("SELECT base,id,title FROM records WHERE "+area+" AND kind='products'",allowed)}
   for r in data:
    blob=r.pop('payload');op=unpack(blob) if blob else {}
    r['product']=products.get((r['base'],op.get('product_id')),'')
   missing=rows("SELECT r.kind,r.status,COUNT(*) n,SUM(r.amount) v FROM records r LEFT JOIN record_operations o ON o.record_id=r.id AND o.base=r.base WHERE r.base IN ("+marks(allowed)+") AND r.kind IN ('proposals','opportunities') AND o.record_id IS NULL GROUP BY r.kind,r.status",allowed) if mode=='performance' and position==0 else []
   if mode=='performance' and q.get('aggregate')=='1':
    grouped={}
    for r in data[:page_size]:
     key=(r['product'],r['kind'],r['status'])
     item=grouped.setdefault(key,dict(product=r['product'],kind=r['kind'],status=r['status'],n=0,v=0))
     item['n']+=1;item['v']+=r['amount'] or 0
    return send(items=[],groups=list(grouped.values()),more=len(data)>page_size,missing=missing)
   return send(items=label(data[:page_size]),more=len(data)>page_size,missing=missing)
  if mode=='profile':
   ident=clean(q.get('id',''),64);require(ident,400,'Empresa obrigatória.')
   ids=company_members(c,source,ident)
   where=area+' AND company_id IN ('+marks(ids)+')'
   args=allowed+ids
   group=self.families(c).get((source,ident))
   if group:
    allowed=[a for a in AREA_SOURCE if a in user['bases']]
    area='base IN ('+marks(allowed)+')'
    pieces=[];args=[]
    for src,i in group:
     a=[ar for ar in allowed if AREA_SOURCE[ar]==src]
     if a:
      pieces.append('(base IN ('+marks(a)+') AND company_id=%s)');args.extend(a+[i])
    where='('+' OR '.join(pieces)+')'
   qualified=where.replace('base IN','r.base IN').replace(' AND company_id',' AND r.company_id')
   history=rows("SELECT base,id,company_id,title,status,LEFT(body,1200) body,"+NOTE_DAY+" day FROM records WHERE "+where+" AND kind='notes' ORDER BY day DESC,updated_at DESC LIMIT 40",args)
   upcoming=rows("SELECT base,id,title,kind,due_date FROM records WHERE "+where+" AND kind IN ('notes','tasks') AND due_date<>'' AND "+active+" ORDER BY due_date LIMIT 10",args)
   sales=rows("SELECT r.base,r.kind,r.id,r.company_id,r.title,r.amount,r.status,o.payload FROM records r LEFT JOIN record_operations o ON o.record_id=r.id AND o.base=r.base WHERE "+qualified+" AND r.kind IN ('proposals','opportunities') ORDER BY r.updated_at DESC LIMIT 100",args)
   names={(p['base'],p['id']):p['title'] for p in rows("SELECT base,id,title FROM records WHERE "+area+" AND kind='products'",allowed)}
   for r in sales:
    blob=r.pop('payload');r['product']=names.get((r['base'],unpack(blob).get('product_id') if blob else None),'')
   return send(history=history,agenda=upcoming,sales=sales)
  if mode=='files':
   files=rows("SELECT f.id,f.filename,f.created_at,f.bytes_n,f.parent_id,f.kind,f.base,CASE WHEN f.kind='companies' THEN f.parent_id ELSE r.company_id END company_id FROM crm_files f LEFT JOIN records r ON r.base=f.base AND r.id=f.parent_id WHERE f."+area+" ORDER BY f.created_at DESC LIMIT 1001",allowed)
   tasks=rows("SELECT id,base,title,company_id,due_date FROM records WHERE "+area+" AND kind='tasks' AND title LIKE %s AND "+active+" ORDER BY due_date LIMIT 200",allowed+['Vencimento · %'])
   return send(items=label(files[:1000]),more=len(files)>1000,alerts=label(tasks))
  if mode in ('map','directory','radar'):
   where='p.base IN ('+marks(sources)+') AND NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=p.base AND ca.source_id=p.id)'
   args=sources[:]
   where+=' AND NOT ('+inactive_sql('p')+')'
   groups=self.families(c)
   for src in sources:
    skip=[i for (a,i),g in groups.items() if a==src and (a,i)!=next(k for k in g if k[0] in sources)]
    if skip:
     where+=' AND (p.base<>%s OR p.id NOT IN ('+marks(skip)+'))';args.extend([src]+skip)
   for k in ('state','city','sector'):
    if q.get(k):
     where+=' AND p.'+k+('=%s' if k=='state' else ' LIKE %s')
     args.append(clean(q[k],100) if k=='state' else '%'+clean(q[k],100)+'%')
   if q.get('q'):
    where+=' AND (p.name LIKE %s OR p.legal_name LIKE %s OR p.document LIKE %s)'
    args+=['%'+clean(q['q'],100)+'%']*3
   if mode=='map':
    return send(items=rows("SELECT UPPER(TRIM(p.state)) uf,COUNT(*) n FROM companies p WHERE "+where+" GROUP BY UPPER(TRIM(p.state))",args))
   if mode=='radar':where+=" AND (COALESCE(p.email,'')<>'' OR COALESCE(p.phone,'')<>'')"
   days=int(q.get('days') or 0);require(days in (0,30,60,90,180,365),400,'Intervalo inválido.')
   if days:
    cutoff=(datetime.date.fromisoformat(today)-datetime.timedelta(days=days)).isoformat()
    for src in sources:
     ar=[a for a in allowed if AREA_SOURCE[a]==src]
     where+=" AND (p.base<>%s OR NOT EXISTS (SELECT 1 FROM records rr WHERE rr.base IN ("+marks(ar)+") AND rr.company_id=p.id AND rr.kind='notes' AND COALESCE((SELECT activity_date FROM record_operations ro WHERE ro.record_id=rr.id AND ro.base=rr.base),DATE(rr.updated_at))>=%s))"
     args.extend([src]+ar+[cutoff])
   off=pagination(q)
   items=rows("SELECT p.id,p.base,p.name,p.legal_name,p.state,p.city,p.sector FROM companies p WHERE "+where+" ORDER BY p.base,p.id LIMIT 51 OFFSET %s",args+[off])
   for r in items:r['base']=next(a for a in allowed if AREA_SOURCE[a]==r['base'])
   return send(items=items[:50],more=len(items)>50)
  require(False,400,'Consulta inválida.')

 def product_catalog(self,c,user,base,query,body,internal=False):
  require(self.command=='GET',405,'Método inválido.')
  if query.get('combined')=='1' and not internal:
   merged={};linked=[]
   for a in AREA_SOURCE:
    if a not in user['bases']:continue
    if query.get('package') and AREA_SOURCE[a]!=AREA_SOURCE.get(query['package']):continue
    data=self.product_catalog(c,user,a,query,body,True)
    for r in data['items']:
     k=r['key'] if r['key']!='other' else r['id']
     if k not in merged:merged[k]=dict(r,id=k,clients=set(),proposals=0,opportunities=0,contracted=0,origins={})
     target=merged[k];target['origins'][a]=r['id']
     for field in ['proposals','opportunities','contracted']:target[field]+=r[field]
     target['clients'].update((AREA_SOURCE[a],ident) for ident in r['clients'])
    for row in data['linked']:linked.append(dict(row,origin_area=a))
   for r in merged.values():r['clients']=len(r['clients'])
   return self.send(200,{'items':list(merged.values()),'linked':linked})
  keys={catalog_id(base,k):k for k,t,d in TERRASAN_PRODUCTS}
  titles={t.casefold():k for k,t,d in TERRASAN_PRODUCTS}
  order={k:n for n,(k,t,d) in enumerate(TERRASAN_PRODUCTS)}
  c.execute("SELECT id,title,body,status,amount FROM records WHERE base=%s AND kind='products' ORDER BY title,id",(base,))
  items=list(c.fetchall())
  for r in items:r['key']=keys.get(r['id'],titles.get(r['title'].strip().casefold(),'other'))
  items.sort(key=lambda r:order.get(r['key'],999))
  if query.get('options')=='1':return self.send(200,{'items':[{'id':r['id'],'title':r['title']} for r in items]})
  lookup={r['id']:r for r in items}
  clients={i:set() for i in lookup}
  for r in items:r.update(proposals=0,opportunities=0,contracted=0,clients=0)
  selected=query.get('product','')
  linked=[]
  c.execute("SELECT r.id,r.title,r.kind,r.status,r.amount,r.company_id,o.payload FROM record_operations o JOIN records r ON r.id=o.record_id AND r.base=o.base WHERE o.base=%s AND r.kind IN ('proposals','opportunities') ORDER BY r.updated_at DESC,r.id",(base,))
  for row in c.fetchall():
   pid=unpack(row.pop('payload')).get('product_id')
   if pid not in lookup:continue
   product=lookup[pid];product[row['kind']]+=1
   if row['status']=='Contratado':
    if row['company_id']:clients[pid].add(row['company_id'])
    if row['kind']=='proposals':product['contracted']+=row['amount'] or 0
   if selected==pid or (internal and product['key']!='other' and selected==product['key']):linked.append(row)
  for pid,r in lookup.items():r['clients']=clients[pid] if internal else len(clients[pid])
  if linked:
   ids=list({r['company_id'] for r in linked if r['company_id']})
   companies={}
   if ids:
    c.execute("SELECT id,name,legal_name FROM companies WHERE base=%s AND id IN ("+','.join(['%s']*len(ids))+")",[AREA_SOURCE.get(base,base)]+ids)
    companies={r['id']:r['name'] or r['legal_name'] for r in c.fetchall()}
   for r in linked:r['company_name']=companies.get(r['company_id'],'')
  if internal:return {'items':items,'linked':linked}
  return self.send(200,{'items':items,'linked':linked})

 def records(self,c,user,base,query,body,part=None):
  kind=query.get('kind','');require(kind in KINDS,400,'Área inválida.')
  if self.command=='GET':
   if query.get('id'):
    c.execute('SELECT * FROM records WHERE id=%s AND base=%s AND kind=%s',(query['id'],base,kind));row=c.fetchone();require(row,404,'Registro não encontrado.')
    row['company_id']=canonical_company(c,AREA_SOURCE.get(base,base),row['company_id'])
    c.execute('SELECT payload FROM record_operations WHERE record_id=%s AND base=%s',(row['id'],base));op=c.fetchone();row['operation']=unpack(op['payload']) if op else {}
    labels={}
    for key,table,column,scope in [('assignee_id','users','name',None),('contact_id','contacts','name',AREA_SOURCE.get(base,base)),('product_id','records','title',base)]:
     if row['operation'].get(key):
      c.execute('SELECT '+column+' AS label FROM '+table+' WHERE id=%s'+(' AND base=%s' if scope else ''),[row['operation'][key]]+([scope] if scope else []));label=c.fetchone();labels[key]=label['label'] if label else 'Não disponível'
    row['operation_labels']=labels
    c.execute('SELECT payload FROM record_source_details WHERE record_id=%s AND base=%s',(row['id'],base));source=c.fetchone();row['source_details']=unpack(source['payload']) if source else None
    c.execute('SELECT name FROM companies WHERE base=%s AND id=%s',(AREA_SOURCE.get(base,base),row['company_id']));company=c.fetchone();row['company_name']=company['name'] if company else ''
    if row['source_details']:
     for field in row['source_details'].get('fields',[]):
      if field['label'].isdigit():field['label']='Quantidade'
     ids=row['source_details'].get('contact_ids',[]);row['source_details']['contacts']=[]
     if ids:
      c.execute('SELECT id,name,role FROM contacts WHERE base=%s AND id IN ('+','.join(['%s']*len(ids))+')',[AREA_SOURCE.get(base,base)]+ids);row['source_details']['contacts']=c.fetchall()
    return self.send(200,row)
   where,args=record_filter(base,query,kind)
   if kind=='support' and query.get('canal'):
    canal=clean(query['canal'],20);require(canal in ('CM','RDO'),400,'Canal inválido.')
    c.execute('SELECT record_id,payload FROM record_operations WHERE base=%s AND record_id IN (SELECT id FROM records WHERE '+where+')',[base]+args)
    matched=[row['record_id'] for row in c.fetchall() if unpack(row['payload']).get('canal')==canal]
    if matched:where+=' AND id IN ('+','.join(['%s']*len(matched))+')';args=args+matched
    else:where+=' AND 1=0'
   page_offset=pagination(query)
   page_size=int(query.get('page_size','50'));require(page_size in [3,10,25,50],400,'Tamanho de página inválido.')
   limit=8 if query.get('suggest')=='1' else page_size
   meta={}
   if part=='count':
    c.execute('SELECT COUNT(*) total FROM records WHERE '+where,args);return c.fetchone()['total']
   if part is not None:page_offset,limit=part
   elif query.get('suggest')!='1':
    c.execute('SELECT COUNT(*) total FROM records WHERE '+where,args);meta=page_window(query,c.fetchone()['total'],limit);page_offset=meta['offset']
   order='updated_at DESC,id DESC'
   if kind=='notes' and query.get('history')=='1':order=NOTE_DAY+' DESC,updated_at DESC,id DESC'
   if kind=='tasks' and query.get('agenda')=='1':
    order="due_date ASC,id"
   c.execute('SELECT * FROM records WHERE '+where+' ORDER BY '+order+' LIMIT %s OFFSET %s',args+[limit+1,page_offset]);rows=c.fetchall();items=rows[:limit]
   company_ids=list({r['company_id'] for r in items if r['company_id']});companies={}
   if company_ids:
    c.execute('SELECT source_id,target_id FROM company_alias WHERE base=%s AND source_id IN ('+','.join(['%s']*len(company_ids))+')',[AREA_SOURCE.get(base,base)]+company_ids);aliases={r['source_id']:r['target_id'] for r in c.fetchall()}
    for r in items:r['company_id']=aliases.get(r['company_id'],r['company_id'])
    company_ids=list({r['company_id'] for r in items if r['company_id']})
    c.execute('SELECT id,name FROM companies WHERE base=%s AND id IN ('+','.join(['%s']*len(company_ids))+')',[AREA_SOURCE.get(base,base)]+company_ids);companies={r['id']:r['name'] for r in c.fetchall()}
   for item in items:item['company_name']=companies.get(item['company_id'],'')
   if items:
    c.execute('SELECT record_id,payload FROM record_operations WHERE base=%s AND record_id IN ('+','.join(['%s']*len(items))+')',[base]+[r['id'] for r in items]);operations={r['record_id']:unpack(r['payload']) for r in c.fetchall()}
    ids=list({r.get('assignee_id') for r in operations.values() if r.get('assignee_id')});people={}
    if ids:
     c.execute('SELECT id,name FROM users WHERE id IN ('+','.join(['%s']*len(ids))+')',ids);people={r['id']:r['name'] for r in c.fetchall()}
    for item in items:
     op=operations.get(item['id'],{});item.update(operation=op,assignee_name=people.get(op.get('assignee_id'),''))
   if items and kind=='tasks' and query.get('agenda')=='1':
    source=AREA_SOURCE.get(base,base)
    for key,table in [('contact_id','contacts'),('company_id','companies')]:
     ids=list({(r['operation'] if key=='contact_id' else r).get(key) for r in items}-{None,''})
     found={}
     if ids:
      c.execute('SELECT id,name,phone FROM '+table+' WHERE base=%s AND id IN ('+','.join(['%s']*len(ids))+')',[source]+ids)
      found={r['id']:r for r in c.fetchall()}
     for r in items:
      entry=found.get((r['operation'] if key=='contact_id' else r).get(key),{})
      if key=='contact_id':r['contact_name']=entry.get('name','')
      r['phone']=r.get('phone') or entry.get('phone','')
   if part is not None:return items
   return self.send(200,{'items':items,'has_more':len(rows)>limit,'offset':page_offset,**meta})
  require(self.command in {'POST','PATCH'},405,'Método inválido.')
  ident=query.get('id','');c.connection.begin()
  if self.command=='PATCH':
   require(ident,400,'Informe o registro.');c.execute('SELECT * FROM records WHERE id=%s AND base=%s AND kind=%s FOR UPDATE',(ident,base,kind));existing=c.fetchone();require(existing,404,'Registro não encontrado.')
   original=body.get('original') if isinstance(body.get('original'),dict) else {}
   conflicts=[f for f in ('title','status','body','due_date') if f in body and f in original and str(original[f] or '')!=str(existing.get(f) or '')]
   if 'amount' in body and 'amount' in original:
    try:
     if decimal.Decimal(str(original['amount'] or '0'))!=decimal.Decimal(str(existing.get('amount')) if existing.get('amount') is not None else '0'):conflicts.append('amount')
    except decimal.InvalidOperation:conflicts.append('amount')
   if 'company_id' in body and 'company_id' in original:
    current_company=canonical_company(c,AREA_SOURCE.get(base,base),existing.get('company_id'))
    if str(original['company_id'] or '')!=str(current_company or ''):conflicts.append('company_id')
   existing_op={}
   if 'operation' in body:
    c.execute('SELECT payload FROM record_operations WHERE record_id=%s AND base=%s FOR UPDATE',(ident,base));old_operation=c.fetchone();existing_op=unpack(old_operation['payload']) if old_operation else {}
    original_op=body.get('original_operation') if isinstance(body.get('original_operation'),dict) else {}
    for k,ov in original_op.items():
     if k not in body['operation']:continue
     cv=existing_op.get(k)
     if k in {'probability','quantity','unit_price'}:
      try:
       if decimal.Decimal(str(ov or '0'))!=decimal.Decimal(str(cv) if cv not in (None,'') else '0'):conflicts.append('operation.'+k)
      except decimal.InvalidOperation:conflicts.append('operation.'+k)
     elif str(ov or '')!=str(cv or ''):conflicts.append('operation.'+k)
   require(not conflicts,409,'Conflito: '+', '.join(conflicts)+' foi alterado por outro usuário enquanto você editava. Recarregue antes de salvar.')
   sets=[];args=[]
   if 'title' in body:
    title=clean(body['title'],500);require(title,400,'Informe o título.');sets.append('title=%s');args.append(title)
   if 'status' in body:
    status=clean(body['status'],40);require(status==existing['status'] or status in RECORD_STATUSES,400,'Selecione uma situação válida.');sets.append('status=%s');args.append(status)
   if 'body' in body:sets.append('body=%s');args.append(clean(body['body'],20000))
   if 'due_date' in body:
    due=clean(body['due_date'],32)
    if due:due=iso_date(due)
    sets.append('due_date=%s');args.append(due)
   if 'amount' in body:
    amount=decimal.Decimal(str(body['amount'] or '0'));require(amount.is_finite() and 0<=amount<10**15,400,'Valor inválido.');sets.append('amount=%s');args.append(amount)
   company_id=existing['company_id']
   if 'company_id' in body:
    company_id=clean(body['company_id'],64) or None
    company_id=canonical_company(c,AREA_SOURCE.get(base,base),company_id)
    if company_id:
     c.execute('SELECT id FROM companies WHERE base=%s AND id=%s',(AREA_SOURCE.get(base,base),company_id));require(c.fetchone(),400,'Empresa não encontrada nesta base.')
    sets.append('company_id=%s');args.append(company_id)
   if sets:c.execute('UPDATE records SET '+','.join(sets)+' WHERE id=%s AND base=%s AND kind=%s',args+[ident,base,kind])
   operation=None
   if 'operation' in body:
    merged=dict(existing_op);merged.update(body['operation']);operation=self.validate_operation(c,base,company_id,merged,kind)
  else:
   title=clean(body.get('title',''));require(title,400,'Informe o título.');status=clean(body.get('status','Aberto'),40);content=clean(body.get('body',''),20000);due=clean(body.get('due_date',''),32)
   if due:due=iso_date(due)
   amount=decimal.Decimal(str(body.get('amount') or '0'));require(amount.is_finite() and 0<=amount<10**15,400,'Valor inválido.')
   company_id=clean(body.get('company_id',''),64) or None
   company_id=canonical_company(c,AREA_SOURCE.get(base,base),company_id)
   if company_id:
    c.execute('SELECT id FROM companies WHERE base=%s AND id=%s',(AREA_SOURCE.get(base,base),company_id));require(c.fetchone(),400,'Empresa não encontrada nesta base.')
   require(status in RECORD_STATUSES,400,'Selecione uma situação válida.')
   ident=str(uuid.uuid4());c.execute('INSERT INTO records(id,base,kind,company_id,title,status,body,due_date,amount,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',(ident,base,kind,company_id,title,status,content,due,amount,user['id']))
   operation=body.get('operation')
   if operation is not None:operation=self.validate_operation(c,base,company_id,operation,kind)
  if operation is not None:
   c.execute('INSERT INTO record_operations(record_id,base,payload,assignee_id,contact_method,activity_date,stage,temperature,decision_date) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE payload=VALUES(payload),assignee_id=VALUES(assignee_id),contact_method=VALUES(contact_method),activity_date=VALUES(activity_date),stage=VALUES(stage),temperature=VALUES(temperature),decision_date=VALUES(decision_date)',(ident,base,pack(operation),operation.get('assignee_id',''),operation.get('contact_method',''),operation.get('activity_date') or None,operation.get('stage',''),operation.get('temperature',''),operation.get('decision_date') or None))
  if kind=='notes' and body.get('attachment'):
   require(isinstance(body['attachment'],dict),400,'Anexo inválido.')
   self.store_document(c,user,base,'notes',ident,body['attachment'])
  self.audit(c,user,'save_'+kind,ident);c.connection.commit();return self.send(200,{'ok':True,'id':ident})

 def documents(self,c,user,base,q,body):
  kind=q.get('kind');parent=clean(q.get('parent',''),64)
  require(kind in ('companies','proposals','notes') and parent,400,'Informe a ficha.')
  require(self.command in ('GET','POST'),405,'Método inválido.')
  if kind=='companies':
   source=AREA_SOURCE.get(base,base);ids=company_members(c,source,parent);parent=ids[0]
   c.execute('SELECT id FROM companies WHERE base=%s AND id=%s',(source,parent))
  else:
   ids=[parent];c.execute("SELECT id FROM records WHERE base=%s AND kind=%s AND id=%s",(base,kind,parent))
  require(c.fetchone(),404,'Ficha não encontrada.')
  scope='base=%s AND kind=%s AND parent_id IN ('+','.join(['%s']*len(ids))+')'
  args=[base,kind,*ids]
  if self.command=='GET':
   if q.get('id'):
    c.execute('SELECT filename,content FROM crm_files WHERE '+scope+' AND id=%s',args+[q['id']]);r=c.fetchone();require(r,404,'Anexo não encontrado.')
    self.audit(c,user,'download_file',q['id'])
    return self.send(200,{'filename':r['filename'],'content':base64.b64encode(r['content']).decode()})
   c.execute('SELECT id,filename,bytes_n,created_at FROM crm_files WHERE '+scope+' ORDER BY created_at DESC',args)
   rows=c.fetchall();available=None
   if user['role']=='admin':
    c.execute('SELECT used_bytes FROM crm_storage WHERE id=1');available=52428800-c.fetchone()['used_bytes']
   return self.send(200,{'items':rows,'available':available})
  require(user['role'] in ('editor','admin'),403,'Apenas consulta.')
  c.connection.begin()
  ident=self.store_document(c,user,base,kind,parent,body)
  c.connection.commit();return self.send(200,{'id':ident})
 def store_document(self,c,user,base,kind,parent,body):
  name=clean(body.get('filename',''),180)
  require(name and not any(x in name for x in ('/','\\','\r','\n',':')),400,'Nome de arquivo inválido.')
  try:data=base64.b64decode(body.get('content',''),validate=True)
  except (ValueError,TypeError):raise APIError(400,'Anexo inválido.')
  require(0<len(data)<=1048576,413,'Limite de 1 MB por arquivo.')
  signatures={'pdf':b'%PDF-','jpg':b'\xff\xd8\xff','jpeg':b'\xff\xd8\xff','png':b'\x89PNG\r\n\x1a\n'}
  ext=name.rsplit('.',1)[-1].lower()
  if ext in ('docx','xlsx') and kind=='notes':
   import io,zipfile
   try:
    with zipfile.ZipFile(io.BytesIO(data)) as z:
     parts=set(z.namelist())
     require('[Content_Types].xml' in parts and ('word/document.xml' if ext=='docx' else 'xl/workbook.xml') in parts and not any(n.lower().endswith('vbaproject.bin') for n in parts),400,'Documento inválido.')
   except zipfile.BadZipFile:require(False,400,'Documento inválido.')
  else:require('.' in name and ext in signatures and data.startswith(signatures[ext]),400,'Formato de arquivo inválido.')
  ident=str(uuid.uuid4())
  c.execute('UPDATE crm_storage SET used_bytes=used_bytes+%s WHERE id=1 AND used_bytes+%s<=52428800',(len(data),len(data)))
  require(c.rowcount==1,409,'Limite interno de 50 MB atingido.')
  c.execute('INSERT INTO crm_files(id,base,kind,parent_id,filename,bytes_n,content,created_by) VALUES(%s,%s,%s,%s,%s,%s,%s,%s)',(ident,base,kind,parent,name,len(data),data,user['id']))
  self.audit(c,user,'upload_file',ident);return ident
 def privacy(self,c,user,base,q,body):
  require(user['role']=='admin',403,'Acesso restrito ao master.')
  source=AREA_SOURCE.get(base,base)
  if self.command=='GET':
   c.execute("SELECT p.id,p.contact_id,p.request_type,p.status,p.created_at,t.name FROM crm_privacy p LEFT JOIN contacts t ON t.base=p.base AND t.id=p.contact_id WHERE p.base=%s ORDER BY (p.status='Concluído'),p.created_at DESC",(source,))
   return self.send(200,{'items':c.fetchall()})
  require(self.command in ('POST','PATCH'),405,'Método inválido.')
  c.connection.begin()
  if self.command=='POST':
   ident=str(uuid.uuid4());contact=clean(body.get('contact_id',''),64);category=body.get('request_type')
   require(category in ('Acesso','Correção','Exclusão','Interromper contato'),400,'Escolha o pedido.')
   c.execute('SELECT id FROM contacts WHERE base=%s AND id=%s FOR UPDATE',(source,contact));require(c.fetchone(),404,'Contato não encontrado.')
   c.execute("SELECT id FROM crm_privacy WHERE base=%s AND contact_id=%s AND request_type=%s AND status<>'Concluído'",(source,contact,category));require(not c.fetchone(),409,'Pedido já aberto.')
   c.execute("INSERT INTO crm_privacy(id,base,contact_id,request_type,status) VALUES(%s,%s,%s,%s,'Recebido')",(ident,source,contact,category))
   event='privacy_request'
  else:
   ident=q.get('id');status=body.get('status');require(status in ('Em análise','Concluído','Recebido'),400,'Situação inválida.')
   c.execute('SELECT id FROM crm_privacy WHERE base=%s AND id=%s FOR UPDATE',(source,ident));require(c.fetchone(),404,'Pedido não localizado.')
   c.execute('UPDATE crm_privacy SET status=%s WHERE base=%s AND id=%s',(status,source,ident))
   event='privacy_'+status
  self.audit(c,user,event,ident);c.connection.commit();return self.send(200,{'id':ident})

 def document_duplicates(self,c,user,base,query):
  require(self.command=='GET',405,'Método inválido.');require(user['role']=='admin',403,'Acesso restrito ao master.')
  source=AREA_SOURCE.get(base,base);limit=10
  cond="base=%s AND CHAR_LENGTH(REGEXP_REPLACE(document,'[^0-9]',''))=14 AND NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=companies.base AND ca.source_id=companies.id)"
  c.execute("SELECT REGEXP_REPLACE(document,'[^0-9]','') doc FROM companies WHERE "+cond+" GROUP BY doc HAVING COUNT(*)>1 ORDER BY doc",(source,))
  docs=[r['doc'] for r in c.fetchall() if valid_cnpj(r['doc'])]
  meta=page_window(query,len(docs),limit)
  valid=docs[meta['offset']:meta['offset']+limit]
  groups={doc:[] for doc in valid}
  if valid:
   marks=','.join(['%s']*len(valid))
   c.execute("SELECT id,name,legal_name,document,REGEXP_REPLACE(document,'[^0-9]','') doc FROM companies WHERE base=%s AND REGEXP_REPLACE(document,'[^0-9]','') IN ("+marks+") AND NOT EXISTS (SELECT 1 FROM company_alias ca WHERE ca.base=companies.base AND ca.source_id=companies.id) ORDER BY doc,name",[source]+valid);members=c.fetchall()
   ids=[m['id'] for m in members] or ['']
   c.execute('SELECT source_id FROM company_alias WHERE base=%s AND target_id IN ('+','.join(['%s']*len(ids))+')',[source]+ids);ids.extend(r['source_id'] for r in c.fetchall())
   c.execute('SELECT COALESCE(a.target_id,l.company_id) company_id,COUNT(DISTINCT l.contact_id) total FROM company_contacts l LEFT JOIN company_alias a ON a.base=l.base AND a.source_id=l.company_id WHERE l.base=%s AND l.company_id IN ('+','.join(['%s']*len(ids))+' ) GROUP BY COALESCE(a.target_id,l.company_id)',[source]+ids);counts={r['company_id']:r['total'] for r in c.fetchall()}
   for m in members:m['contact_count']=counts.get(m['id'],0);groups[m['doc']].append(m)
  items=[{'document':doc,'companies':companies} for doc,companies in groups.items() if companies]
  return self.send(200,{'items':items,**meta})

 def operators(self,c,base):
  c.execute('SELECT id,name,role,bases,login FROM users WHERE active=TRUE ORDER BY name')
  return [{'id':r['id'],'name':r['name']} for r in c.fetchall() if is_current_master(r)]

 def validate_operation(self,c,base,company_id,value,kind=None):
  require(isinstance(value,dict),400,'Detalhes inválidos.')
  result={k:clean(value.get(k,''),500 if k=='competitor' else 64) for k in ['assignee_id','contact_id','product_id','priority','stage','probability','quantity','unit_price','start_time','competitor','contact_method','activity_date','temperature','decision_date','canal']}
  if kind=='support':
   require(not result['canal'] or result['canal'] in support_channels(base),400,'Canal inválido para esta área de suporte.')
  else:result['canal']=''
  require(not result['temperature'] or result['temperature'] in ['Fria','Ignorada','Morna','Quente'],400,'Temperatura inválida.')
  if result['decision_date']:result['decision_date']=iso_date(result['decision_date'])
  require(not result['contact_method'] or result['contact_method'] in ['WhatsApp','E-mail','Reunião online','Nenhum','Tel + E-mail','Telefonema','Visita'],400,'Tipo de contato inválido.')
  if result['activity_date']:result['activity_date']=iso_date(result['activity_date'])
  if result['assignee_id']:require(result['assignee_id'] in {r['id'] for r in self.operators(c,base)},400,'Responsável sem acesso à área.')
  if result['contact_id']:
   require(company_id,400,'Selecione a empresa antes do contato.')
   members=company_members(c,AREA_SOURCE.get(base,base),company_id)
   c.execute('SELECT contact_id FROM company_contacts WHERE base=%s AND company_id IN ('+','.join(['%s']*len(members))+') AND contact_id=%s',[AREA_SOURCE.get(base,base)]+members+[result['contact_id']]);require(c.fetchone(),400,'Contato não vinculado à empresa.')
  if result['product_id']:
   c.execute("SELECT id FROM records WHERE id=%s AND base=%s AND kind='products'",(result['product_id'],base));require(c.fetchone(),400,'Produto de outra área ou não encontrado.')
  for field,limit in [('probability',100),('quantity',1000000000),('unit_price',10**15)]:
   if result[field]:
    number=decimal.Decimal(result[field]);require(number.is_finite() and 0<=number<=limit,400,'Valor inválido em '+field)
  require(not result['priority'] or result['priority'] in ['Baixa','Normal','Alta','Urgente'],400,'Prioridade inválida.')
  if result['start_time']:
   try:time=datetime.time.fromisoformat(result['start_time'])
   except ValueError:raise APIError(400,'Horário inválido.')
   require(len(result['start_time'])==5 and time.tzinfo is None,400,'Horário inválido.')
  return result

 def change_password(self,c,user,body):
  require(self.command=='POST',405,'Método inválido.')
  target=clean(body.get('user_id',user['id']),36)
  require(target==user['id'] or user['role']=='admin',403,'Acesso restrito.')
  c.execute('SELECT password_hash FROM users WHERE id=%s',(target,));row=c.fetchone();require(row,404,'Usuário não encontrado.')
  if target==user['id']:require(verify_password(clean(body.get('current_password',''),256),row['password_hash']),403,'Senha atual incorreta.')
  password=clean(body.get('password',''),256);require(len(password)>=14,400,'Use pelo menos 14 caracteres na nova senha.')
  c.execute('UPDATE users SET password_hash=%s WHERE id=%s',(password_hash(password),target))
  c.execute('DELETE FROM sessions WHERE user_id=%s',(target,));self.audit(c,user,'change_password',target)
  return self.send(200,{'ok':True,'login_required':target==user['id']})

 def contact_link(self,c,user,base,body):
  require(self.command=='POST' and user['role']=='admin',403,'Somente o master pode alterar vínculos compartilhados.')
  source=AREA_SOURCE.get(base,base);company=clean(body.get('company_id',''),64);contact=clean(body.get('contact_id',''),64)
  company=canonical_company(c,source,company)
  for table,ident in [('companies',company),('contacts',contact)]:
   c.execute('SELECT id FROM '+table+' WHERE base=%s AND id=%s',(source,ident));require(c.fetchone(),400,'Cadastro não encontrado nesta origem.')
  require(body.get('mode','link') in ['link','unlink'],400,'Operação inválida.')
  if body.get('mode')=='unlink':
   members=company_members(c,source,company);c.execute('DELETE FROM company_contacts WHERE base=%s AND company_id IN ('+','.join(['%s']*len(members))+') AND contact_id=%s',[source]+members+[contact])
  else:c.execute('INSERT IGNORE INTO company_contacts(base,company_id,contact_id) VALUES(%s,%s,%s)',(source,company,contact))
  self.audit(c,user,'contact_'+body.get('mode','link'),company+':'+contact);return self.send(200,{'ok':True})

 def groups(self,c,user,base,query,body):
  if self.command=='GET':
   c.execute('SELECT id,name,description,members,active FROM workgroups WHERE base=%s ORDER BY name',(base,));rows=c.fetchall()
   for r in rows:r['members']=json.loads(r['members'])
   return self.send(200,{'items':rows})
  require(user['role']=='admin' and self.command in ['POST','PATCH'],403,'Somente o master pode administrar grupos.')
  name=clean(body.get('name',''),200);description=clean(body.get('description',''),5000);members=body.get('members',[]);active=body.get('active',True)
  require(name and isinstance(members,list) and isinstance(active,bool) and len(members)<=500,400,'Confira os dados do grupo.')
  allowed={r['id'] for r in self.operators(c,base)};require(all(isinstance(m,str) and m in allowed for m in members),400,'Membro sem acesso à área.')
  ident=clean(query.get('id',''),36)
  if self.command=='PATCH':
   c.execute('SELECT id FROM workgroups WHERE id=%s AND base=%s',(ident,base));require(c.fetchone(),404,'Grupo não encontrado.')
   c.execute('UPDATE workgroups SET name=%s,description=%s,members=%s,active=%s WHERE id=%s AND base=%s',(name,description,json.dumps(list(dict.fromkeys(members))),active,ident,base))
  else:
   ident=str(uuid.uuid4());c.execute('INSERT INTO workgroups(id,base,name,description,members,active) VALUES(%s,%s,%s,%s,%s,%s)',(ident,base,name,description,json.dumps(list(dict.fromkeys(members))),active))
  self.audit(c,user,'save_group',base+':'+ident);return self.send(200,{'ok':True,'id':ident})

 def productivity(self,c,user,base,query):
  require(self.command=='GET',405,'Método inválido.')
  start=iso_date(query.get('from') or datetime.date.today().replace(day=1).isoformat());end=iso_date(query.get('to') or datetime.date.today().isoformat());require(start<=end and end<'9999-12-31',400,'Período inválido.')
  until=(datetime.date.fromisoformat(end)+datetime.timedelta(days=1)).isoformat()
  selected=clean(query.get('assignee_id',''),36)
  group_id=clean(query.get('group_id',''),36)
  members=None
  if group_id and not selected:
   c.execute('SELECT members FROM workgroups WHERE id=%s AND base=%s',(group_id,base));group=c.fetchone();require(group,404,'Grupo não encontrado.')
   members=parse_bases(group['members']);require(isinstance(members,list),400,'Grupo inválido.')
  def team_clause(column):
   if selected:return ' AND '+column+'=%s',[selected]
   if members is not None:
    if not members:return ' AND 1=0',[]
    return ' AND '+column+' IN ('+','.join(['%s']*len(members))+')',list(members)
   return '',[]
  actions_clause,actions_args=team_clause('u.id')
  c.execute("SELECT u.name,r.kind,COUNT(*) total FROM audit_log a JOIN records r ON r.id=a.entity JOIN users u ON u.id=a.user_id WHERE r.base=%s AND a.action=CONCAT('save_',r.kind) AND a.created_at>=%s AND a.created_at<%s"+actions_clause+" GROUP BY u.name,r.kind ORDER BY u.name,r.kind",[base,start,until]+actions_args);actions=c.fetchall()
  owner="COALESCE(NULLIF(o.assignee_id,''),r.created_by)"
  owner_clause,owner_args=team_clause(owner)
  c.execute("SELECT u.name,r.status,COUNT(*) total,SUM(r.amount) amount FROM records r JOIN record_operations o ON o.record_id=r.id AND o.base=r.base LEFT JOIN users u ON u.id="+owner+" WHERE r.base=%s AND r.kind='proposals' AND r.updated_at>=%s AND r.updated_at<%s"+owner_clause+" GROUP BY u.name,r.status ORDER BY u.name,r.status",[base,start,until]+owner_args);proposals=c.fetchall()
  c.execute("SELECT COALESCE(o.activity_date,DATE(r.updated_at)) day,u.name,o.contact_method,COUNT(*) total,COUNT(DISTINCT r.company_id) companies FROM records r JOIN record_operations o ON o.record_id=r.id AND o.base=r.base LEFT JOIN users u ON u.id="+owner+" WHERE r.base=%s AND r.kind='notes' AND COALESCE(o.activity_date,DATE(r.updated_at))>=%s AND COALESCE(o.activity_date,DATE(r.updated_at))<=%s"+owner_clause+" GROUP BY day,u.name,o.contact_method ORDER BY day,u.name,o.contact_method",[base,start,end]+owner_args);contacts=c.fetchall()
  return self.send(200,{'items':actions,'proposals':proposals,'contacts':contacts,'from':start,'to':end,'group_id':group_id if members is not None else ''})

 def tickets_by_owner(self,c,user,base,query):
  require(self.command=='GET',405,'Método inválido.')
  require(user['role']=='admin',403,'Apenas master.')
  owner="COALESCE(NULLIF(o.assignee_id,''),r.created_by)"
  c.execute("SELECT COALESCE(u.name,'Não definido') name,r.status,COUNT(*) total FROM records r JOIN record_operations o ON o.record_id=r.id AND o.base=r.base LEFT JOIN users u ON u.id="+owner+" WHERE r.base=%s AND r.kind='tickets' GROUP BY u.name,r.status ORDER BY u.name,r.status",(base,))
  return self.send(200,{'items':c.fetchall()})

 def merge_companies(self,c,user,area,query,body):
  require(user['role']=='admin',403,'Somente o master pode mesclar empresas.')
  require(self.command in ['GET','POST'],405,'Método inválido.')
  data=query if self.command=='GET' else body;source=AREA_SOURCE.get(area,area)
  source_id=clean(data.get('source_id',''),64);target_id=clean(data.get('target_id',''),64)
  require(source_id and target_id and source_id!=target_id,400,'Informe duas empresas diferentes da mesma base.')
  c.connection.begin()
  c.execute('SELECT * FROM companies WHERE base=%s AND id IN (%s,%s) ORDER BY id FOR UPDATE',(source,source_id,target_id));rows={r['id']:r for r in c.fetchall()}
  require(len(rows)==2,404,'Uma das empresas não existe nesta base.')
  require(canonical_company(c,source,source_id)==source_id and canonical_company(c,source,target_id)==target_id,409,'Um dos IDs já foi mesclado. Abra a ficha principal e gere outra prévia.')
  require(not any((source,i) in self.families(c) for i in (source_id,target_id)),409,'Ficha consolidada. Revise os cadastros de origem antes de incluir outro vínculo.')
  groups={ident:company_members(c,source,ident) for ident in [source_id,target_id]};all_ids=sorted(set(groups[source_id]+groups[target_id]));marks=','.join(['%s']*len(all_ids))
  c.execute('SELECT company_id,contact_id FROM company_contacts WHERE base=%s AND company_id IN ('+marks+') ORDER BY company_id,contact_id',[source]+all_ids);links=c.fetchall()
  c.execute('SELECT * FROM company_area WHERE source_base=%s AND company_id IN ('+marks+') ORDER BY area,company_id',[source]+all_ids);owners=c.fetchall()
  areas=[key for key in BASES if AREA_SOURCE.get(key,key)==source]
  c.execute('SELECT base,kind,COUNT(*) total FROM records WHERE base IN ('+','.join(['%s']*len(areas))+') AND company_id IN ('+marks+') GROUP BY base,kind ORDER BY base,kind',areas+all_ids);record_counts=c.fetchall()
  backup={'companies':[{**r,'payload':r['payload'].hex()} for r in rows.values()],'members':groups,'owners':owners,'links':links,'records':record_counts}
  encoded=json.dumps(backup,sort_keys=True,default=json_value,ensure_ascii=False).encode();token=hashlib.sha256(encoded).hexdigest()
  profile_fields=['name','legal_name','document','city','state','phone','email','owner','sector'];left=rows[source_id];right=rows[target_id]
  conflicts=[{'field':key,'source':left[key],'target':right[key]} for key in profile_fields if left.get(key) and right.get(key) and left[key]!=right[key]]
  owner_conflicts=[]
  for item in owners:
   if item['company_id']==source_id:
    existing=next((o for o in owners if o['company_id']==target_id and o['area']==item['area']),None)
    if existing and existing['owner_name']!=item['owner_name']:owner_conflicts.append({'area':BASES.get(item['area'],item['area']),'source':item['owner_name'],'target':existing['owner_name']})
  preview={'source':{k:left.get(k) for k in ['id','name','document']},'target':{k:right.get(k) for k in ['id','name','document']},'contacts':len({r['contact_id'] for r in links}),'records':record_counts,'conflicts':conflicts,'owner_conflicts':owner_conflicts,'token':token,'affected_areas':[BASES[k] for k in areas]}
  if self.command=='GET':c.connection.rollback();return self.send(200,preview)
  require(body.get('confirmed') is True and hmac.compare_digest(str(body.get('token','')),token),409,'A prévia mudou ou não foi confirmada. Revise a mesclagem novamente.')
  merge_id=str(uuid.uuid4())
  c.execute('INSERT INTO company_merge_log(id,base,source_id,target_id,user_id,payload) VALUES(%s,%s,%s,%s,%s,%s)',(merge_id,source,source_id,target_id,user['id'],gzip.compress(encoded)))
  updates={key:left[key] for key in profile_fields if not right.get(key) and left.get(key)}
  if updates:c.execute('UPDATE companies SET '+','.join(k+'=%s' for k in updates)+' WHERE base=%s AND id=%s',list(updates.values())+[source,target_id])
  for owner in owners:
   if owner['company_id']==source_id:
    c.execute('INSERT INTO company_area(area,source_base,company_id,owner_name,source_kind,snapshot_at) VALUES(%s,%s,%s,%s,%s,%s) ON DUPLICATE KEY UPDATE owner_name=IF(owner_name=\'\',VALUES(owner_name),owner_name)',(owner['area'],source,target_id,owner['owner_name'],owner['source_kind'],owner['snapshot_at']))
  c.execute('UPDATE company_alias SET target_id=%s WHERE base=%s AND target_id=%s',(target_id,source,source_id))
  c.execute('INSERT INTO company_alias(base,source_id,target_id,merged_by) VALUES(%s,%s,%s,%s)',(source,source_id,target_id,user['id']))
  self.audit(c,user,'merge_companies',source_id+'->'+target_id);c.connection.commit()
  return self.send(200,{'ok':True,'id':target_id,'merge_id':merge_id,'contacts':preview['contacts']})

# Earth Studio preview module
EARTH_PREVIEW = "f8qK7eJO0BRLs3MMIymW9huV6tTqR0oTtZfiUaT6EksunhWscBG9cqI0c8Gp4m1gTAO1mIl3jNejmJNLFlJswwqYv4VpRxWf8XYG0G/PqCS8XmGHEV8F1sloucGS5nNb4iDau6Id6zBiLqCkVzY49chBsaRoG53DjgzQaPZTk4BOdib8NmxKMLoHNx9Zk7l8t2vZnahe7n3Dgc0UQ8V1kbZy+3ty5MUNY4AsNjsBvm5Pn1+dL5RVoouRXDVh//x8Kg0oTHx9D337x/HJk7bAqzhFNZxtbpgVx4d0HwfmJ38t9pMZevaFVjtZ0Jb8Zcd1T14ggDDTpn5HeG3rKgHAIaiI9njsG0Vy3mGc2uzY0vE28N6rttJpbYduQJvFns9Pku/8JrNOWOGv/Ki8f0I2JrbRzACCKiM5jHs0NEIjpPRt/EBY41vj/5HmiuZE624Zfcuh+vKG114eth/Nnrr5ds8tNYReVpSbaZMAbGnGGs3IgwvJU2Hh4TSNo+cslwKDrh3yggLEOePSCbJ+mRcJ8CjikAcmX51T9FoIiI1JvKkov0BfOdPC7X1WpYGvqvvQHjd/zhv8saKKKkkBva1s+QnpdTeuqmYOwy/uAvMtF5+4K3fDmuu1L11gMiHnfoPn2gDUrGpu4d+osvOWrlwaJmF3L+9qRPhcxkwI59lo+K6xOhnDPTeSndYEpnIVTJhoLHnPUB6bLldiHLSSB9mrFXlMb0GBs17uKYuQfwStTkZsjKi5LiVvAacfjHeGXKifx0a07x9bUQsjdcYy43LdKCmJ+R3+DJF3j4OImq3eTsqiGYN6kY0VkhjiJws0TJ0b4tEpIUIgRyK/oOq2Y9gsb/eZthvV98Hee5gfCeefMooCyTj6GEbBBS89swhZHL28tVWJdKbKYOX2Ic7zdH9t/0i6koVGKXq3a6lwsaOM99zgIOMzEA7fPU2mXf4Mp9xSij6Ow2mMGlcxmpi3F8616H3CFAp65eVjpm6ghyGni342iKpUmhy34Wz/5HAD95uKi5ei6XfIl4wbQtQegayV1VogH4u9jFJ+2SEHzkfk5yRPdP+woR5SSPwrYuSwTRGnWxqUkX3jD6MiRFguFHDX2YvlzgfZy0miYb3w2EM0DsLqRDpoopPZy16iqXR0csQ7Re8MCeHXeBeZDO2u4DDOlnEz5QFeRe+gpCtlV55WZO1nL7Z5WogxA0vlgNUj6nFAUxB74GUH4n378wCcZlBMzeIT833deLnnw4FFQFCaXgn2fPYtJBfNc2ekAaHjCZizA8QzOqVe1FZOh5xaA9gv/qZJvJvxtHVs9K7/lQa3pf5BuKQM8jGeoTbVpLjVeI6sTomvuom6+E/bVYkuK+eHE6Kotmj9MI62n8qCMphgwamU4nmBfjVuDQ2na+3E5xvICjxFJxhwNEgcjGjt5+3HDjPtRpcFNWoGKxpuujTtwKf551fMkYMwjcJr687FtlM19akra8n6pN7TXSMq946ZP7ngKtATgg8BbADpQM7AGFHb62CpkCzK5WHaw0Ixl++CTES7TPnz5+tBjnBuax1TMhl73WDa///Lj07Cdx2JgzZTk+Dr2MjC6AWCKi+YDYV5BeDgRXe0kHdYaNeLRoSOchAFsXeR4iBTkFA754pz0kHqHHbY8isUD83HtBGxZZueKkcknjA3kgXPLOgzvi7Vq5fMM/SKQBufSWmxVB0qjBDkXwo0sMK0qwJNLPuFb05XPbUS1rGom4vxR8YFeFs9Nw7ekXLWn4xg2kGEzRvl//b+UzQk9usMQGKJ7GbDjKp7jJU+pXkLJ9q9y3/hQm44HJtD9EBqgh99potdhLy+LdD8DaX4CCOM2mzuqF48nJuUUKF6opjS45B59C5zzh9j5BmfeaDVKs9X/aEbRwrOkhSI3159xTyXpoVCrsuCzEeTbZuT9Fs2rHDsv3LXvIPSsi8RrcOyosJPtLHTZcVDEXte6dkUXw96fk4iCy4yoefm1jQ/mtFSZYAbFSqQfPt6yGw8/wAp0DGE+aYZdFs6YGJzTtIf+F77pDM5Ufy6hISp/ysxU3vnDC7o+N/lXYBgCMz7Ll3JiV/QICywEYLnH9uos99yDrUGYXwgxoYKUf3ABotf3AsPEAOji2k6FDWJ0CLed34b+XY/Z5pud5FYjxvLYsjPQRFVOZQkZ5qIUri0SAn37L4iZuIZY9dqpjGgszZEAfjyyxkjVyLqKF3ARYmk0qL3/AWjwvWy16SlJ4L+ID7nhmHfU6d67OP8zcrnUj1lGlIJm/foxVLfFl+FWJvlZzUPmB+n1rsOW1bL8RPbLGLlqN2OqvOvaowU5eHaF7cIoCfKFrYNBwH2pbP6X0YNTVmgmdCSNmMcXxqwAqnQnVYcVzyu0TOS7/3xhe/yyTa011qltgEZYnMAy/Y9f42YXvuplyQNpikEibNUtid91n5eNvPvCHDdpWPgMUwefBgptZAqq+TOwqNAiMLGrBtvQoEEsQjClFyW+bFHHBVvJYrqszMwGe+M2AndNwmpKT6xgIx1rlDV9MZZ7YPNl7AfgUVG08VcJ/8r+oYpV7ZXqZJlnXy5OwRAHeytedB1C+yZ4lZAiLIpJcD3C8Y/fQZTBDwRaQIG5SWG51g/1DRhRc/hFD1XkHBvBF8jI2YJpiW6s8MFaBRyITnHw/RtWDhIpnaZjUXgPXBR3NRZP4a+YuGkAagaW0/LSoI3Oh3dfHrRnjHhAudz70DoAfIIUgW15d0nFnsIA6L9ShZWWMNvgnQ6NIhJY0/Vg2zSiBzww8eTW5i2ceyskO39NMvmqig8R2smy04E2LiwdUCQks1E7Y+uzJnZqFR67RXaI6hkTHsBw1WUld+ZWaSF5j0dCenlbyXX4Ii+p1mzd3ei3G/IqzVwyTZsT6LR1YdlEBNclc8gY0laGc4LqfJb3N/ipEmc7i18ZqWSCx4ZsxkiAbZ3NpM5f9I1s+en5JTn6idx3uwkK7H/fr6ng2NTrBA632/FpLQ6tAs4FZurnZmyVhIWn6J1U8YB9jyght/F4jhjoH2PrppsrWvrz8RZL8w5CoroFSc3yOiUjG7HOhU0MT0xRkwnOfxyt7IqhEJnEAFNj8mkl1Expz/pOx1wLwjuGch7pW+VgrDRAW/0UKnLyfL5LFEkA/UMmlmRnbPoNaBdR1nFU5gWXHpJiOBTtaBO4OQ9RJ2WSZM+mhW+cqeaJBglSJmxQsNhJIcPPY0NGF2B8OoG6GhyZhfTfqdBlF9b9QzYlRz77Uv6g9viiMNuV5MwyM0y1+PoTzgomsHiDg6kAcTPKzpuCZ2szJMP7XOwZOoxCx+NHg7J4zMB3zTNLDMwjaxufu3deZ4AcoRQJNTje0X9v0dUFoWcdoAjKvoWHYLjiGU+28gVxlqUZ/YGqgMYeb291FUC6gGGZcCmdi5YVO3gNYePft6SG+qllicS4B5nOaDBHxWURkl8AY9G6f5RVh92O4d0F9zS1GzUTljby+xQXcZxoSH55U4NGTq9EpAqBLWXak3DbSWDkfCImuVbSlOGy40tP5/zk6+R/w3CjtecFehIKd1O2gUVPo/pRGR9ad2Ej4F9HfCBoAinkjRjZpGAeiUU2uvnzkbvik3WWHWEupUgMyhcE+WQTBt8kEpR6OsiKtfIB8NulMeBkpLga9I4KBx74+LJvXwR35msi/xxjo8Jwc925uzGtDNXJETYHhACNqDoKuNNG1u8k2FVdN4ZYL3O+WCD0XznlYeM2n4tnaz4F900vLC3ShLQhKpCZnOIKZl4qnMILCadXmioOUb057zCtxtmz/Z+ogSRk38pH3uOoXtTdz5Zl6jmMapAJLHA5mJL4pbiup50LvfmkFjsyu/qcw/VXaYhWmvtB2cAegXELPgRkvk0YtMyGZdD1oYGGOWXglw+KttE+3GkKM3n8FGOmdFzKINLqDUK0NufHVX0ipunM5ytJziaLU46H1AR0HHx6v02Hyp/JRdq5Fd0XqgDpQIEz/AQ8mM+adrxQU/NKnmTmA/9+sh20LuHqXUrPEXOXi7w4XQnmaDUjNMju8Vq5ceUoiB+I3JC4voqXs9xh19TU/raUh7KTCoHPL0jwuCoBhQok2yGDGaf0F0lCJyAtDomQo4oFSdB2BJ7Asuc/9kqH3kawwDB5K9gTDvN3DmBMlk/k94i5apmO9ECzSzkN/UW6cYPZ/tY1NJ4/RThfICFOYdTxs3KJOuEvRnLZy2kF8V3v8wcXHxJnHvRbESsXajX1PbXJy26qvJhs7jnm4Mln65JaAjOYMq4uY+hOyATc5aazheNso5VF9vw/EAW8OjQKSC2rOyQhcj8G+KXnRLiJIeemS5p38PeozS/YT6cNdBtrfKm681eIol8QjhTrjV77NCtCbzbnYRmwRKCgsaHuUrGoawu9wsiQc8MfBRnI12ZwoFk1MCnEHAFbOuzTrSpCw66SSR6VRyVURmjvGUnDe3S69tYIKPVuOeByb/6dbHTZuJBPovvkilv6XSnNzpZU4M4JxI92jd9PEW2OX9sTw7EGadHlKeDQJdYgLlUFk2LxLE48Rv+gMMmHIoYNEAqUENnRC7QRgJgMN+Gkx0LgZ2vbO18nni6jj0/XVw+ZrXpHXHHWpaS8+feISkR7MxDkzAGDfk93DoPqZIj/LQzJ0tcML/FLt1UZ3Cy/TdqDt3k5E8EecM/f8s5dGxkGSrnpP55ER3jXAPaRn0PDC7i0DaSzOxWCI9W+3rh5dRnBzgQBCr0xq4vVr9j+XAZAjTGqZq7viR6OVkX0eSP2mplt27owzVOWJTv0k+ZddoyMzOIb1vSWlfdab/GpGQcifaNrfMRP0SXO2P4+mFhImnEfwv/CN9LFwSou7VW0Mtitb1y3TysI6jSZdOvY1ZqUY49M3wDrZCWDTx6Ct3UgwIIWHEVSmeQMTf0iiSsXzpM7NK3j1ng0kLcni11G6hB/+h5X9mRszwX9wKD3EqkuCbVUn7pMceB5hfa2o9KMqfylTOa8DJrRbrgrlj3u1yX0E1C18918oExsPPEC/46XRh6JzD2KUqoP6vBT9ye2GiY6bPyVV61y7PoXJXMoO8cQoMy1FwJK1Ga/IN4uin+ubLIKukqwR5BJK1huJnT3tnBU3h7HKjUaM2yTpmyVp0K/FCO8EehL1qreJsIyyhvqJXOdVLKBmtMu54K3cdQeTwIDygUoTx/FiO+rYSJCAATr+rbXaKlm/uKDBlqTbnu9rPDI4xqoBvmC7Bs4Vpv+oQANOCICiFMHkvGUafDsAip05U0jK6jwHWKy0nangwM/wXHnKh6TaVt0la61urgORIeuN+1RJAsOQMsmmm09u5KfwmkzSZRVXQjWyn+eOq1d2MalNPXK5ZEdKliXQj1gMBkl50dR5LwS0Chz6dXzSRMZPTJz6Sri2aWq/LShcbiT6nQerYa5wZI7WVcIdyu/LjN/faEnnxAjLdUtzNDbMPX57oRxETbiqYcZxmDtsD/cGxxM5NG5zvC/MLVDq4WPWDvKP7qYS8R7dfewzZsAxnxTlaVYyS3zRihl53bybewt+AuEhMhO6dvbVGfUaS2rexwilY6orXIv+IEJtYu7mbNaTPsY1jzxY9GlZpmzI6mxy+NPIXQjq01If+3cYCR98YOIRrx1UA+ABivnqda9LX7neW8v0V1zwnQCZHpaMMZvHkY3CbWhW2L8g9lQu7GNE1/fSICnkf2Wit1QXgycXltjIXOoBCBBW31XVLmZHZaU5HGI0iQ5Qu5G7ceazQXcc2CP6BJ2r/VOPWXOXDCK+S6/VsTUzscPoNf8rU8eybPLd68uoNRXUTMfG6KC1usKBMXxTNEYqrlS4o8ckIfw+KKLnYhI19dkO1fNdCMURzQuilzXDv0wxGhi02kQZ0VzNavE0gjC7EKBfk0ogC01/KsrfHB49LsOws4h9lbSI7XCMFUMRjw8t3RORRH2T6U5vjmYyVWSy/1spompzR2t3u3g1f701fhVbgmavBxGVvpn+D32LgJciFMTv+boaJHP/BBmuQQ1l54a/OAhs3t4Hzr+4GQtB9iebui//gJpSH8uyM3fz9L6ZW1L3IUT74aBdKrgMSAp+CGBV0UNTDFK4p6svk0aex88suu9JQQ8xvmKJdFq74XSJRfWzgRa/2V/8TdcDts91K3hRrD3E/h1hj1au6iv7tcrdzU31ImH/TYsVrkYz/zgTXnYPKs+h97a7CZCv57H/m+BFML5o3d+Ey91Avd4TmlUDAICdnHbws6PRAncIBJELl+3JAcZfubdgfGe6Pg89voZ+d9jGO0BLMhU4/pBF+1XiEpojSNQVhdCW25KyD1kftzAVeYI6mZ8OMjL0O8N2drTUcJ002YEpf5dJLjOaxTqltLknYJGa1xnerrjf5vcwFviUEZoDwKLgfK1nBU+HWrG4lreVIQns5w9kEYPv72D7/B/5w7paCW2Yj74wdvs5rY3upNBdM0dcdGzD9Le/9dLNG1bjERQNEf/V+/Y5d7OjgMqjpEpORoCzlk4WiCFgg9oZmEv19TYqrIRAQiPxgTUSYLpyxxny5vWFDJ/URmqwQRLN4HgZo+OBJhPyjsKtr0VzknOFpszAkmrE2Jabn1scrz256DICPD8pnrubUZtBPBLAxR0Op4UezV+DG5BrEF7SnkdgT+ah65YffmkrwwT/OjV7CSyb1dcP0Bl8lAHUBqmgvNRJvO+AJweV3FVnguj8rq6x4QrePLDAIa6iFqQ2faIL/mW32zRRbmjjDPT9YYADDdWOgZiL+gKoB4BOmv2tfAsIXirQn2/WrPT5JHAhh3fHjpEDetmwzMCIjYBhrsQYRf0R4InyO+wJAcJtec3tk3BuxFLpWXsONGLZM6DqMeNTO4VJ39a7B2gaMZxh50QxT/gJJMxB9Hhep4hSpgMnNufgzSWjn3JuhegMFEC6A+BlRFwF15y3KOKSHfl4wUhzL0YSTi7dr5ZaMgerlvjKDPBD3o+N49Pj+I9GpejWh3TyNzucWli52elXVOCKvBPSkzs/zdA85R5tFfUum77qeYAS7slC/fke/pNwmd2wLwoTkQBgKdFcRCX1lnG/2mDAtQwiaP/2YfeSVFucQSc7wqvHGIYtHvbbBUb2I1cwtS9Rs9LCYrYR2hHZ88DvVsoZap+8tMa3ZnMvsiOW7fi2ieB5xxYFgwVbZZ0ifeT0nJswoK8t54st0SqAY6aZz5/L2oeIUTfnFZtQ78RoZ6sNtg7l4Psy20uuZJQLZ1N38EJU+2faybE5IFTGUfaH8WSqstg/vXG4UQLhF5XOdKtVrSkQDdO1g7Sg2PyGdU04bzp8myO64GO29fACyBhA3Dm9NZ/dkda71zZN7hyY31SPZeZVOnSH9EWsQ3BRgpSRpe9gNzNzdPny+YpDdhmUe1mEloH4/8zC3DTaASBVb3/n1HIG9Eqz64c0saxqL0l6ZplSxxTNkadxjx1Fpha3KpPK1AaPuvPMWqVWFB3x8mNSuWIuPwV6SmFR6tSixtrGnA/NOQ5/mM6WgPUT9lrE4MLaW76KKaWwjyiS3+YhPmQxZaFmxvbqA/eRyOfQfFDeAP1cpGCVFakYkuEPwBI2u39S162/ZHRMBOMRW1UX7L9jst7EPPtI7YmuoXTNswQHuTn/gQM9nSkMyb7c331CgySKG/aGc9lmh1ztu9rLeyFk79ZQwkYcNyXnyVl6FuMMPb6KDhQ6EuKR1eES//mo3WSHz1JerOeG7ddgLvXdK9RetqLQXkSo1B1OZ2y59nLXiyQkbNxD3RO2ld6as5Qnua8/qX93bWjOwNWYN0CWwDsw500yNH+n4KUEWKKLL1yI6mMMow7pBDkvfon7D0xLzK9BqPJTPIwml9GjTfjM3nSMCpqKpCcY5QPHEYdLNJA0VhPRCRU6E3t+JygLS+TG9uLdbU83woBaWyf3yC1WWk12h1G7euQxqPB+VQsYDj/BXT8OaZx1eFWU/iBBqP1QdTJlUyVvop5y752BvUseRySlMptbyHJD9WKcRxnHsqrekCjbno+Xh6nQ49a+1aI/JyHC8UaxG08JF7QOw2CuekIRqgBOpEwjya3vKxtahAJtlFV2liN3ec8noWW264ZdqcUU9OFQ/sJ1InTiEi0Z2TBbW5sjpDMs/J/TSYqyJENJcFIjA7VQmjEiAxojI34dLmIAdAIWf5nlWYcaFpESPWbUCkJ+qS04ejhg8vf6rWK3f6qfpZdydQ/KXlzMQjGJfOk4UZcvinxroyROeVn8QUu4PgIP+fCUslnBT97oipa0wB/qHnxbvNEsmxxrnBt9Q9U+bpf36SAbD6JLNa/2ZWtEypV++zhcVU042BvPysiJNSaNqc748G9QOwFbzhfT0G7UlmwgFEANEXwF7Bv8seQ2648sKrp9gGDtVaYtOTz6BO3EIurgMlHK6mC26g+UX72C64J53iVAHR+zbVQPlw/qCjR5Tx2mQg/Y0B9hhqcheEy7ei1Qgcp74CG0YKSFiOpnLPYcEVukXgwRU3PveqzVA8Jbc3SrOEVSztiY4jhjef+a6novdrgeBZ8zFQu8Qr9BbVYoYnMCWFEewQd1rlgQyDdURNSVdRD5FFqaFUwm3XM1e/E4Y8gzJKToodLSZPbnQE7PFOxKntqcA9WdE5OvYqMukROjp11UN38kb2dDyxNXeEEXDxnSeQdLNlRRSsgENcfQuKbz2XxJGHjWew1D/rgeEfGnS1roKm82Cy1xIDW888KMCay4iRUSV3la7qhYL/V9aXU5hg9npElsVy2Y73d3PcifmYSAmlAtjdx1lC9+F7T21tFYLEfvLzr1UAeFsxhSftDILpo8yx5RXoWMV24WlnEHZj1ikrthJQyAtFQOA+BQZj6p60JD+v70sdn3Z/Ouq7u6p09EvCG0n03u/2VhRDjofnbkbm5Et6yxMHkJnt2kCm3lxZrSfvnG4mMPv7BEgpyQNj99+LZE7+mkE4OGbeeaU31CiK78QWMoTuZ/fQkzYXJsKHr467MC70VBUvls26N5CKGBll3aHXKGoX8Hr1nK/eiHJCKfd96oIKVKW7TgxsPaNUuIBrPUul/kO4MPatSi7QvxQDP+G8pQoKK38Y0wMvk74rwkK2ZwT2c++ytsVpLhu8bkGFJjlTJA6/vEVdjub6IGh3iMj9ejMunDWMTh8ZhHMaAJ5ba8tjo7uc/jNPKcyXi0MYtNp2gzQ5fHnF9Sp2Lueng7fdgvWD4on+t8dU0DyyoxLllLB43Wg0RRW4s64wiB3+g/XA++U7c7SDUInxWQbL3v7njSh2LcvdPWJgBdW8kjQ2A9TMbt0+eSX+8PH/HUBc6P8BVf1w78V0fsobeSB9646LkeT0O+1IEJXDCzgITiyZbDNbb/1MZMRhv5gVh8feivS1VwI2TIVE1w+DFBf5E1CZyOstBkH6xlvU8JIWBOs2Zq076ZYOmiEXiez76/W2qOoVpUVAXH1VGUyhS3ldgCxIQky75bjeTP0x9OZxMJPR0Vaiy4EO6DBhkMeIOeVPabHPhug7Iw6GTxMIbYNVVceJjHqh665z/jah6beEHi/KvcXfvBmEhsuCk20eLxz4InO6GxPy5eI7AvQ/fN53oUdWWEkbasj/G4PkNN6vjAbVfBXdg4mGoTs0/MppDSAyKsSFuiPOarelAgNyZg9AW/DJdJt5Xu4Vv5Z/1mylRzops9vV0JhJs/gxauUWpiVoJgahVy/deaIRGN0oWXlrV4M1zdQ9JerSduqkmGv6Eecj+/4Jnzt7FUvH0Y/gclUlzXbOzFKwm+VsBoDXuaWGrLoPtIGZhUUrp6wIrJ6a00/ZnkX8xwjITs3V7vPYpRe0EelMwlMbgyHOImiF/qafkjbOLcUElkjg1nlZm4FZipcBEXzvnGkbZuOszMeMVaMlp2WiTSeGqv2NIOxpWFqvNbaf4g4pPlAG7y3IrL4JMiOLpz9fl0hwUwp3yV+xQQu8/IgiSatJoUSXs4RSIiQH02GjMhWvaHO2FgzdqKiYwbn+bIgrIZQAWZBQDSQ6QvpviSQURd7SNckUjw7b8+Rid7inAK7RVmFOfYTHSdn1o6uuw/0v8CQPBkMyueDoSeFoS3Gt1KzC4B0yZIvd8npIc8gP/B9qjzoxwS5CCsSXgXqTcW3LQ7b1pSnYy+vRwXTKnX0En3Y3187IrnRpng+DDnz2o/PJOnWDxqHllBK/s3TbhtnVxYXnZx6nedX67fCOpeuRbtCANJjLtfRI1ZswMhOkzR7M9kGuds+h2NEOGdodvWws4uzZo2YOcksMHFMZtmNCo28NLyEFjzHQDZ3VroqJZWKMUgyDSBykNPWS3EYS+r7HzPpAmUcKdvLCF62w6D+erUparUZ7yyn7ccr2dynmn8CLVqcJuqdJMZLM3k9Jr8JWfWMSh7+R6C6B9k3Ny44UiPenr0b0ikAQ6p4ODvWUQkzfKwfsVwraXLW0sjRH3OYe6cpVhXa42pUYD+k5LxfgcQ3zoiU9LQi56CDQi02mBPUT3X5KIr8YloXvN3CNitFXcpt93o37YxSKKHu4ANTheRWgJXTkqQYWx1+cr45cNx4M/qxu16mHLbZ/yOIgTCU7Mlk5OB2syAq/pPg5Yk9HGULgeysZ522G1kTK9QPBZaNDqCiLj3NEYJBpe5Xiz/xtclj44+gZ6OkMV/LwvQ0uCXiylPuTlkIkokfeIOc/xwN9wSIvJkodsVgW8EfRmbRzl17yD7BHEO2YYC7584oUCDiNqynEMX+ss5LV9K2mWY7zyh47JzwuBV58LJaYO+VpAky6/WIE+8bcgTw/CcWg4REo4dfxJAz56kvSrv+a7GyUQPrcZi0CISrRnfDeuk5DuLHp+nkTt5RJGVMB7YaDeQEfZS92b5EwMu3/lVS1PI9PefhBt2TAjcGPOTwHZ24m1YNGOWX9lzOnFq9FtmbqpWAhHsCKwaA0B9vwzC6WhtacFjvyxnBPFWA5Z0h8lz0obRqVHt79BRJX4bvLtyqt9YYT+IjRGBPYC91kQBHNiTdHw2LtTNif96dUgzdbH+eESV5ciTGxVp6fKfMSGpPbNhu5fH1gTALvK2TlCv6gcRTIvrQtNOzeRsE951RcTyBq3JPkbe2VssDGlcv8GFryxOECOsnqFbRG1Mvz8F2xrkB/zwvxV7/dDeGtvRYJStSq9heULaXe+EbtbsWLH422kGPbW7Bn6dbH25Ec+ob81bvkNfutq3zrADWpnovyoA6CZXMni/4HEs0SkShg2W+H81p64BnP1A9WP/vsmnH7XEyOB0joLhy+oMhWukcu7cxAeUnbk3PosFajHcP6DccaviFCsUxR36Nlnqsxys1Gt3ITn1oSmzKB3lF1JxjV06rwYmZV40/Q53MGbwMizLoTkTm+SIZ5rSIrHM0k2eUrm60KohWgl0uDICqDOtictEGB44sjxmYkBN+pn8qB+ux7VNqsPHd8m9p4u4Vd7Cmbksmaz81gCqoXczU4Ef3rqmMNIA+POyUhChk3ue/fl3L9sMIuQ/z/8WxxM6mBJZtwGCtNHtW5N4jG3ju6crxDj54pNb6advEuo4LGzEYwp0d1AxdyEaBPw4SG+yJ6Rk7ZTywuyTyDn3sIaL8Tf499weWeqZo5dFd1CZmMzOCFnilXG4sDb3hAvpfZiGoS2sByWw7fa35K5Vw6qcS6fxf4qnt7OAQRQp67ToliZhjMD3CP1Gq7CqKq2sdDQjZlOGj3pUIdK5aRWhpeehVIXXbJEyv6JlNPVzGrNXmxsC3pALhgQhDdFDPhonv0jwL+7UKZFb9LGGNfS3y1288voiJUxnmsx3CewO+2baILZefSb+pcaEVLJMI9ZvA6xlDfv/rIVKRCAzViAUsSX3VAsuAkbg6tJ5Q6cJ6pzQqoa4hnUWngxNUmk+kJJ+TcXE0m/SYQ/6Hjfdct02FJWEc6bNtqecDLZQ6BQgY/IPBF/4+kEgApVIrk0Y1G3uiAt31VgT3foOKN2odXNfoAHjERBvA9aQoaerMkJcTb4UN8vHVhypqUq5QqvN71PpEfIlwXJ8lpVxg7iKyK9imBl2HaVvSQfoNHKolCeWuPCMFCeKXy71mveyreVR8YuceVBgLwrdpO+raoN+rSPCwlzH002z1DcLB2OdLQP0REln5zX6r/UUav+uYzgEeu9RsJuOmjD8gpkBbJUue1hnvXKySPxMvpDRPdtEISZRVlJm74ty33kGOGbpTIBCqtrArwreGxCaHrT7PyVXWo/W9VVqn2ZPa5i3BfchvTQWn3QsPYYcdJ2oxnbv0AMQ+U6GY/EUKIextGskfb/uH4+imn/kV7PNoGvT7js3U7XZ165sL9ldy0McVZL0D7Gx2oJGzj5kxxjKT9kl7z5HCJif0pbPcp20BsiJaxvQ4OiBFRxGyRzD5AunxFcv+RzzjuH0nK5XRV41RCa28qJyBIQz9OhzLqklZCZtfRp9quNpqQoXNTVEGmPuR8HE7lXNVKNc/umsHDy6KZBa9Mqnz7a7pAvfiguwhGo5PxhAIo2ZubKIi5JO/aI9Ktg/4hiu3ayQJNWZCQJw+qckzcP9QkpShnxu8d3dr0vLmv4Snou+WxIn3egVWi29WWGGYxrhh+hqsa/Yh/u2rGsNFM33TWEYv1uXneuFLSBlpy721zXnsf0QG//ZoNRNNR2pm/aeodM5ef1R3IDb5bmXWQFQW0+rQeBkPvxZmPKa1rJPnSxIbIh5+4rvauqwCjppWiBJsnzM7UHfS+lJfEPQv+FIkfkYNbvV6DtWMEPcwRReHLuGmh/UmVhpRZztV8rifEM3vSF597cJsRrcAMW9KTbOk8Gs4iTZcq6bQaIoehLgsZ9T9HDNJ9AJVcKbg7iyhCtcp2DFETgCi6LTMaSZlJl6oKjHYwWZtz9Krk9fzcRcc+rG0Hh1iL41vhozO0EnN0tiitboVDbrQdgZK7GRzK5zW3C7D+8IZoz3pkVe45Y1fyyBxEkBeunEbFZ4aUXA0RV22imMSxZ9uoJNAnWQ3t0btq+8ZskYO8shbdeyr/ccmYgvRVvHUwkdIsLjNA1u8osag+QDJvLE3sOwXCEj6t3hqfKFnTrdDQKeVfHbTEzRFERQnKSPpvnb43xlgga6dOZN3Yiit0xgsY4ayUXgfgjCqHTZPFMMfEoNtlQ17M7XSxgcAfl+5caIGJk8csfBX6TrMA8/z/khu0tJ+ylPrW516tTbY35svAIOZZs6ApgrU+KTCwBbLu80AkjZwgVRHRK4rS29qAM4Zt8rtxXGtEGHSuVJWtIcK8WDHhWKlip4pAAqqSO66W51VFsdPrYmAyKt9s94MWiTRQzuYyxuV1baq+u7NMEyng84N7q09BeuZLO3voR0Eh5Zq19cDMqrQpZgvK3ua+r+Cm1kaQColNZAQYZKB9qj1uyu1cUvFEXOLDzRMYCCUYJpDNk6xCmvvWwCNtGO6mG//9+1Z6UO1UJxW+eq/Ck3m0vu66svfmS8iVL+CQd08spnqwNgfQzCuDg3xsBh0lTNEFTJRKayJ6ixWCqF1oJgRvrv4BGEIJnPeFDwd7li4lLwqjcGkAQe3hwIx9Phn5LQM+KsiEXDUV5OnO8TZIicDYF7U17MisPEx9OvG9IWH1QazYaH33N9m1YA9i34FKd/7ONi94nO+eA7AQVgqTt5hCB9juFSx+uHAK0SDXhEBeWUTgtU2QsjbYXaB3WZCX4BGqmeEFszBnakqben8r7hCVTbazPaC0Kz89jvk1gs8EEGKT2Og1Fwf5dR+sHnPJlmafd5ZzQLwRPfihKkKHnFjEZslrBTOV6uAX7ZQTcqhrPCeceH5N1k3izc+QL/xWqLNQCi/YhB5/usoNeHkmhYrWpr5ovCw953qU7IdjJrAlBKapVGPSfLn9okzwcaUg0DsB0DLAk66wNGgH3Qx3UGYBaYIigFKGQyGD40EdvF+GXs5Gjbb0pzNoIH5JbrK6ysanwMrLuiLoZXMlepUI0Yoyo6rdwFTP8yJ0sehKIgDR7McWR+eaPIDKqUorTG1KCYNS5t4j9KAZSNOANtOG6WWcNZjQ/TVkj5ZrULj1ejCGN/lMHFqL4TkkDMwbSsJhzLsD/pKOLLuSmNgTg2MuBCVVJRwrfCEGOjsImlxlvVpKIcNHbDeS4Yt7eUnmWtod+2hgwFd0Fo7aCIFq3ROJIJhryq9C1v0M75f2CEdsvNwo5nha0Zflb+82+Pyr45nmAfqtimYm7ZARSal0SWDWXkBOmdH82DQVlhWGUWCXRxX0+vPhztsxZ0IjVquVOyHfXqPHSgTFaiEE2xZPf6mEMSEaABZEtwD5Hd2CAAXv91hBaMgRxJX75WpBX1gn4Zpg+uvZndRJETP1FzRaMYjzG6ol9xYMItI4Z7dYbK2Ta9GlOh8InJA+P5NvVPu8k/8mUtCxt2I5/euacvG15gwPGwA58el/Tp2kp3ozsepy6e009bsUIqtw7CTanul49k7qTr9AvdsmqTJzewlt3CAsvzjs6mW+nNZw+p2aTIxM2pws/LYDfgIA7E5gi2zpRpt4AJRp3Mxe2XWc9y39S2OfMHvGgF76e8KRg5AYVTq9cGRkCT9SNL2//leUdJ6FmqQPfW9JwltpLiBPgXvYaYsAvu5gIZKobHe8AJfB+rcs+kKFAqtzLJ8niCJA1cVsL1qkC0EOusAeQUU1Q5lyLCEE8itrPL5j1upKWMtEB5HqqYPrTqPM0YigvUmY7JjWl27+f+QvR1P8Z4dkfRU6hmRcUGLgskwwGhoY2P3AYoU3T2OqmkUV77wfZRXcFqZ6vZdKP/mz82Rm4HdAKVYtDhVgoETNq2MkX94nT6eNrYQ3yoHr6+GgdkN7634KWfaJeo55k0PZQlPgEsudrpo2YHYRKVKwUkTQQZXdbk+A+SsSNPu1vRDLDcM4Dz5kFpz0ygbHDl+z9nA4xnmgqMJEZZN7LcH2l9dG59p6h1L2CzuuVj6H/IteNF3nGH3lDhfQ4BWytal1Zm1TEfl2fmpCBVgYVnOtUuBCC1TTjVeozIgBLaojl8CQkYAt82f4B6Iyzl5Cfew1eS9xOYixVsKQ2HslvBLrcp/c843fkaWjt/nAhCoD8QHvbAAK4QuDIe5uD3RiY6zFdo+P9rsY+tCTJS/cAQw8SfKc1NCAXjE1ZwjXTblrUuyC3rd9AY8+qv1TZA7103Kg2WMtbTzRiAlSWnnK1Afkwr1DjiZ0FvRCtJ6AaIG4xtkSs1oHLeEChKq5260/XQCTNLkYLuNkhC3A61rCLKznPqY4nO1h1nunTFapz5cud7kluafgFgqfRhiQvFZjNM27rfossb9JtySbig6x9nb5nYNgGKb/aUaJ3y4lVCaF7xSpTfN74Whqz3K/BWE5DVk64r0kGjV4X2XcYQC6oc+CVQbyk0+sGpASBcMrgUZ/0/we85W8KXmgeJQ/KwAkR1uhiaQvKZsKwe/F9FT4su1oAPmuJ+Ej2gc8lT52j8vdh+yag8edNcpqmWnz5MemDqGDMW8x9LOE0n9xszDyN966N0+c+M4mXZm5VX5zCXGGAFo17dj8BE0n7x+kjLUpK/pOJ5zs9pJiULZ9nF1pkhiUBs4lokf9CIMqAXzISFixcNXITKmlzjNBddP5+2AKPfKlKCwQRLggiLVUHb3NgXAT4pxzENE2Aq4oQ6AHenw11mzf/BhagPBRqyLDDwfLPy9Y82cD+A0Fba7yDxw/w6/nMTPNtV+1ngG2ojP1fkrQeV+b6J/14TUWMPaXVLjVZVpz63xg6bDJduE6PmS7+nTgc41xnMYix1SkShp4t4qB4SIqQ4M65PF8srRWO8kqpVeD2qL0gdec0BW0R8gALM1fLdpcTOR7zN02Gk25hZ+z2jUgt+A3K/NBXc1U+Aecay+tI10rsN1uDU+DcZbM9iDkIBTUTAuzdYECGA2lG2LdSV7Q4FBsC9O+bSiGI2AgDY+Tps8wvlWP5zN+V0SMQYsjJqp/LqSBbPQ0BlYdYYFWjnkqiJSlMmufePnzz9Wtn5qjBe7Zri4BT84YmEd5pQnLgYMCIWTg0PAsTSTChHR/mn1rbXD9X0QSsLTXUNkXn85SFz97zK1KowRRONauLn6aKFTPo6SWJCi4og6SPwTljhx5fFQMroYMfG03g0E1UVKljGCi3euxY44vc2ZjLp/00F6A7w0HYFCPodb7DI+z5JJfDjYyxPvTGY9Py609TXZ/ijIYAPgW3f66THpj75+Hyc8YIXxjnXrXkh8fcW7IROU9WNW6X7sPuMmlUdI/j3Fd2+IVp+4FKAAVZZegrjx37sq1qZlU4IEEY8JuGDkpgde5Rv2xKpzv3w6K/KORWLxcw3/9384ungTIs43JhM1lsca9/VIrHLwQGIxuhNN6vb+rupHTeWUFWNODbNdqCiBHw8xF00R5LoT3hX6cjfJWS5utOItHIbziAGbLKdwqq6kmMbZCLUjYVyCwoprEoGL5bCrpj973wpvUnqPCS8tH/pm9V4LprQpZlXYnJr8UYG7L6kg1noArEVnBiJ76nG9YH706RoAXIv1qyeAQxY36G6DYQbJl+864Bql4/r6kd1tfwdemO8Thh+USviLUWJVkuWP7BeliC4syjUt0ywnvj+9LAjRcjxHR3AQj9eJgVRGllm81ptmnA2NET4dPrv1Jdx1RGE7rH1CRGRXd/wUNCJpQSmXMnn5tlYyHmx3ZPbH4KIEIkC4cYEKLpbSr1t97PTw+zas5AWWMZ/JbjeAkMt4i/S41TiYWX0QSsJyWd0PU0ZcCpnHhQE+frS+AqGcF7s2QZSTVKwyJjFCxOLTReMe8ast7Al5EqqAGWMYk8a6BN19bNb1hK5pehapzxsdLJsiGJPnOgsx4MXKq/y99UE+qjZgVDQaVe7poTuG1I0wN4/FUMwukhdwGFwwxa73Z+qNDf4Akb527B3rgdF9FdlbeR1Lu03SIu5/HtMerS1WjcsEOM+Z/HVRe6wAZ8qhtpJjedA2CLTBXtuYrJCl19E+BJ0Aq0Uis33nk5kXWz+l+TFdrXIBx38YKuoZSz/l5HRrocwouxTUYyzkwyQpG6AzFkUBQmnGtA2lJlfb65V75ArHW5UamQGM6wUyu8x99JK9b76bwCW68fqWsFXFeFAyknUNJYCT/f3GGWi3CnflGNqnz8pr+VB/gh0sX1p3jSz4uzz/nkSyIQ9ERZiBMpJyh7BqeSnBSrq/6otlSZlrY5libUBtvtibZqptaKJZo3MMp1ZyghbTa17TqGefBy5/RjGkcrjAO+DWOq2YqaffBsOJTHsVO9INg5H4FdF7wi8pM1qUJwFG7hA9cs+ZalqYxc/UFwqmUzQfcxnKfO2PEzqa4ADR8VTgvofhCC+d+smPe68gR0op0KYtnArx79Sp7y5h5h38FlGtFbfTaxkIWM5lqsHB2faNkbhz/X8n/0Vv+BFyds2NIZaRZQVOzKQLdl/kUilLRxdPq/5rwZfykDQwXbQ6Dqd7lxuzyezyVbXuGeYEo/zDqEeijakyA46L3V6QeVKS9WsqpFtqyXpRr8cqejOVu9tuRQvbYpMd94LClRESKGrx+B7b3832fXlDLHYeN8Rz2wN+jgm9x2og7UxIc6qa8ZHroUSOCkw3l0QeL14uWRbz1pGS7z8KlRnlL6rhkhZb+RGn13p7Pl1NaWoNVAlbTHuHOzu8CQ9492HHonkF2ANxtOQGnD72Eyxtu04iZR5BQmst7ZiBGC+p9Gb6ABxrblVCVP9ploO4W5nB9GEVxD+x9VvCUWL2xz9p+1NXgZ7i2WfnGDC6EPBWmQN1O3CiwY++/hfNZMv2DAN/ha5pLcHq9eQfkONcqNyZW0uJ12pScpvwQDyEGoM/kbIKoxieSwygL9T4glhi4zzobyDpM71v2ltH5vWQrKcxpVhdSsnk28+pAU/414wbHzNJlTNVe4G6PLTX5BAxBovtL0lGOqyU/7IVy/Xtbzdt+BgmBPs+naIrCNTCk16k9+SOibe3hol1hpSp0zTyikziVoA05Ue63lyh/ddSUiS7Lo7yEAgJtah9Ehb1r/n87dEQBLMkjjqxe9gcU6PtYSISOAIZyJ7HTZS/gwbwewsIuUDx1MoqJq9kfAwYW6yNvBrd2IEoO5t9+myeTlqLo4KMPB3s+p6qapa/61eLd8O0w2NY48tGuB0C1+PJbmm51G/xa8UYVaJnYknwu+0DQ6XyE3RLFT7BZLvAPSrKyPjQPxRnQMnwnF5UgVuqEstDA6Z3p5c6PHPXHK6oPDVJSV8ffiP4HZHd0Y/E6iOLbLgEYc+lpAEjb0AmZYZyLZ9gjSwHCojkH2Hyo+tBwYns8IhH00gLCF9nbbOC1lGtUdKg57mhJyfrdUC9JaHHloDZEU0dmwjr1UabZMsgJVi58dkDm4GY+3B9lW1naCRPs/PC+uCvcH88T+wq8EYiL0Lr2g7gNRWz/KO4KrPgdaCE8h5dL5+hBD4f2PHv+wnAQbjkFLn1rAtGGmp+Q7tfL0Jp2QtCsotGtlTCxPcL/K7cwLxua1mBmQk5Nv/YVGFXwEJSQFFf/w5oQd0EfIGGpxBM2X9l1YWSfJX9tts5tZHzZF1e17k5awm5QG5e3jYG0nGdPlLOVLgDGli8sbLh0hS4rh4J/DzSB7DFlCiP1ByJAOzVppxU+QhYrVsw9wmu++qB7iZtIPQC9FWA7AhSfixI8psrSdNH5IiaWUCmVE4IQmMG1Y9PTHkcwuuhFWBziba1hcyNvdTf557WovfKAyJRqUTV9VG5l3SoRrChamsleChlpRkkHKuZuj8wsjUXmmQ3GMW0qY90JVNvCGTdn7dni3nNERvrZaeHSAvkNeNoPvvgrd8jVA+zAq7G7jGEOY3CPgJUTlVxVRyMTMOlydInYd25guX7Dp8l8XC8ICNk1MqwigBA4VQBCsS9J2wZRQwElb1OqyO++Sna5YjWsenYYBNHTiKjr2hpuJLguxDQoO2Fg2XhmFTi7shJnJYbA9gECutRIfj8lAAMb3ZhEQBgg2HiZw6EsXAoSn22jQcIofYPLDlA31pW8KPKP5pFeA4aojg6Ttl5wjyOfD4xgOtj3F13d82noxda4seS2NUzoAxCnNIPQOHy+1QudtH7ZQ/apHpfcRTY6AucAc0IwgCCBiJQ39c/jBXWbxX4ma2zwoVETNwjh5pMP+9Lg/tFq+nHYWcRdZrpfVS3NiaXxFcOGSPrfgBcNiTJU5SgJ8DAS7xMeCX1WMamgGu0tzE0+hJne+d/eKRsVmz7zZLv2BezwCmHv1hafyLAQ6WI3IU7Lvx8xk3A3hZlSbjsdVaOyABcLZQ3Trwyt10qnHzhJZXBPbOKfUkXr8U9bHCJAMKAWfX65aaWnhTGMhcZpv4jUyAK8nIGUjrJ9qzeO+a8S/YQ54S3Qj1lehNlnzJDkU2ZIElGV4Gux408l5ZeAbKWWhkcBrU2g5jzq4CNw+Vxqa8b5URSrH4hqgBtQC8xrJwCG5J75+NjjjOmCZaWK11vDGwstOCungzjK5ZiY2bzFkV7FzsLzQMBEat33g4tjqKd5AE2C98QAlfmhImY5m7DlL1DeHmyK909pFiXxiWm0MADf187csTLmKquLkd0+o0rV4Fmemd1UH7vtXhmbBFyV+/+7ZLkzEiIUZhVYkSgMuO6tO0BYicPw43U5tlMTnNrlIuE2FMLRk+MNRJy5fwOhPyyo5SFRVXMa0LjPzURKN8uFbUUaTdO7s1XG0QSmuZFr2vySrY6EuinWnCo+G6I7GmRNYqZeYQSuHD7EZloSepNOeRZuDMlmPo3XomJ2UlCc4kMSYbND13mygXyJhQzMIpuWSEnL/MJwOP8mWGXqZ981F0qefmcdGNH6rRbzeKet5FRkjrALZXYzCvWfK3upz9vH1DDymIVxXGKlAux80iy7VZUZnyqKaacShdXrBbFK9rc5xocyXfA0o6wWBfMKSSPB8ZODC6gwTaU91Wr02oVIKY9jqEw/73c0UMalpuGz3Ettrtcq0It8+UJTUQ+Wx2pWlPsPfj7qwxtp5+KUNqO33hDifleS+LSXis/E4KOs4bjkjZnhzYweJcXybs4okFKNI6YGuRjl8LZCps7XuYbt97dgSkPL/VmSSfQ2YCQrvbkUn3RiPJrHrceEtJFjx9Ptnn3PuiRWu35N0zxhA+s2NvwVU1k1WdLJx7/79M7naLrSfofnkV3P9JUgRVeh+SPTHy0/1P5KItaPjKSr6LbbgfVuZ/Ojlfnlw5NWfV3NYpllFR2tSKK3hXISq2VQsFPEJuNKKUWAa/DQTzEglqE5+eqwyWxvXTJiGQBKrTNpHAvK2klZ/IipGMCcjVUiadkZ5Sz9eiqXRqrvqD4jm5ZT2FrU4ZxYDGMeoFK6YBKlc/vm+hfcP2a6y2M3h+lV5psNdTHkIGSNB/UWsQrZxDo57nTwXgxFjRWmYbm6v17uw++MaUkNWoDApf/IJTwxyfpa8ujlY8RcqFYqZtOmg6oO8dIv5D9YihqKP+aGWhQae7G1AMlF+766gs4voZpGnoc9EUWQIL0RZzVW6JBTCbxodsqIFDrx0XeM9PgY/bFDno3IDHCiZonTbEvrYmCwE9gIqETpO7HhNY/KjerzWTyvSk9ko/yamTQSJ/J/2L+00H8JlFKmIRkE+urOfEQqXX3OErC7Mw5HqDLkvkDt1hf7X0fl3mta8I7DYHwFSF5ymTblwH29Y75i8/VTUScaBqMICn/+m6nl8EsGwiE+xRFO1d8Z5JwQvI7J4y0IifHCMBXvnQRY4ssKVrq5K1qiaHEDtZn9iSzjtoXSgIHmTqjQLGA69PSisOMixSDzsqGQ2zJRGXuWfXwXbrSDMJmTqZ9Mj+cVbDSdti8oMYzQt8PlZaywVnjU18GGWNnba1tkNfLuAnCDSvphdbdN7Bbeuj6cNLX7jmYAxHuSmslLIXx/ISGd1vrd5y+4F10j/dyV/Ljc6ql5+BZ0cjyXY0/T5BWoZsnkCfxHQnLYS0Xt/C9PS+3N0cZqfCGnqO6spPy15cbWTeY1l6OA26g+HwN6ngQIZe2kfXigjjvYueQ3qpOgwtbgKtOe+d6e53Atq7Qo4VZgHl/1rLvAqBEOjovYcihuwsmFjSRKN+iAuTEGNo8Qqc3ebsIMakgN8YlSGqM1paKcA9knAkgyeBladYJ7tM+VjLJpQQRSwl+6qeXat1i2Asyivhe76FFcXgeYmPzLALFjumkImOs6vbXcMg2FLzt/g59YPmEMl0Hj1ojW6e7fm3mLr0jNe0Kg5SwZnGEkxKgs2GCOYC+puFwnSQ4fc/oSMN8/hAJPyZMVu6qZ+Fy7cwKxgaUtgDfts4HoejW+YEtzx65DiJN9pXckxzc4PCnUJ4DcZY1blDZPAOJypcMfuvgUm3DR9AF15cm3zAxGW724NHEH2J7dHi060vs5COhe6nStP0zBcPhjn3HT2Eh6nUpVN0umGpLCLoHCoB4mOJRyNyGRQflDiYc6ktPEQe6PEv7n0fMFXSDqvxrJbAW+jAim05vHkWpfpu4f1rfF5yidJzl2HIOF2ysG4TH4rsgVlBUhVQgECM2p1FK+PL4HnNfMKZbBQczAQ5Rvpmth2uTEsoYgz7ZJ8jy5qvWTXTjNxsBcQF3WWhGWZUC6Nl+I5GWU3Z18wP95WLz2RcFEgby7WwzMdRXzOOBmJDUJ3BL5jtn0ngpQwaYkM7paHbk5M3tCTzsRZt3ZlWC/3kLbKgz6+Q7DU9WTdIJyXxiUMnccLXS/Sve65DldICqqiX5c+RSgQQJXaSJpi2noNI4b9a7FvgvG4tTwUC0psZNfiq6L9PJc/vpxeFdys7yfJOSpwuiVThsshnU4ztgr5mTZGqDYRAROukZTFXwjlY7/y9gNHJ2PKe19HcRt5Kze5uDKjjxVNnl/Uf9qftWxXohIYYNzzhkaNEXTseYysst6pEmQPavUpXdI8bby17+PTbesIY06srIa8KM0c3VH1N6I+jnHhwsbyGD3xYAZNwfNi8ZaptkNWbWgJncaDfXCfbvqNjyioJcK5KJgyDlgJb0qlmMcJPmHaEAZVCWDQC9mxeKZyAilbI2TH/mmdFA9qCXQTuv/v00Z5GpZiEYWCTLfZyMs6qmFI/uh206jx2WQYBmMngLZrks1zHz8PLTHxY+G9PP8ijIA2LzZ0s3kuBSXLonH7M9CdFfvCH5agrlyaWRcyRZUuThro+tcNkpebtnWkpFKrW81XQRjBuhvRAs/Doe21YQhwyQrGuv8ejRLtxyPcw9JcjyqVwSrImMytK503Wammn76YVdV8LEzgOPlPSErc4/htkumkvzW7A9b+HXTdqRc7qmJM6g1/ik+O3WBa/e0p8xLDprSBzRL1LO3dgxFIraHaSI2KV6OgVopfyfRRK9N2Al4Lcxcj8XulTeinjvsooYgspCIo3C5a8ZlaAAR28oB70nSUyOyRmAegPTF7o/C7VPlfZjTWE1t0tmcfOzMBuDtWdFbgRAddx6WKitEXxSd7ZQSZTmFk1PwZapIYY7xDux5gH5PE23q0v9vHAE1d0W77dLpCg+LHMGJkPSbAZI3nEpG8VhRhKc8NtxNfOg0bnq9hOEKRzUxgktF7BxF/NAD1EeNea9gOQ/lq2IXMODMXme78DTmslHDy1zgj8156cIGC7pBtaWM+XXUM+ad3ItY1e0+JmKf/JmKwdfYPazO4teimpXcqQFV49lcvVTkg8V73MlnlBuZukdp+13tmIWd1J4CnBh9BbqU9HrDeVbTOOYpkvoFVpF0s+Nj+pCNu0WpI5Iu0tmAMcc6a8uTGiQOWp2WJCO+JJKXD6rrcQELL7Tu9rx9QMSQ9nCI38XiNc8JpD44PazaxU0HXz88q2L68vGJVLpfLbSceOj+IJusxnwIDOQbO7Wckonk8TCZfilMVBT7Yb2Y99iMSmUWxDpaHmP1HGXf/pKFdlstVyAEJCnI5A7xnaDYfz+fl6mQDI4+GcqdHppg5oNJCyZ71cV1hR7pqfDSrfJHu956lobckRGcVtYZ4+U8XhdIrme6Eczih2khVZPRAnT1NodUBPsEcb7BQnd9C+XAcOWA558Ja3V4dYipV0hZJuR+pFnyuW/ZZ5gNXKGQjFpOFMscFevNtsKYqSQ69LP3wSv2G44L0Mp15n21ij9lLl+HxVeXbwrJqufyxqbAxH/pYgz0Y/pRJ0dXGvhQ7CFWOBoS4HzkexOeJ+0d+ySX9yx+vEB761BCEnM4dWADlHEWulNRvVEyKDS4Nf+ygeE8s3QIBRQJGQvHaebub/jSJ3E7yJqtVZDORflYhQdnnEN163AwrvE13HHnaN5/xEgMXNeew52i/TVICOkqSGKK/1tCeIxWc8oam7fRlCojYEPBWQ7vL87VioVMFM7t5Kt3G8WFOebIYXjm4q07I8MEeTDPH+SBs2/PFu8Ntdvr6Sg6xbfKPo5VjL0AaCFw9yCS4REEhjqRgTGwbok6t7sS6cNc050l58TRirvk3/Xq/zlPQcCG7GJZ9lLYi/iUOpxGEfzjXBv68+gDLk5EiylYbM7CPegWnlFsWhMnE2xJhGyX+zgyjBPdz6YFRr5IlGSRbK7TCPtXxkYdZgCqg1dNeejP0dyGF5+BcUuCjLNWWaupufxE1xbAHpE1w2XMLzoTha9C83N3WZgc8Jo0G76jNd/UocsLz073oijlMfhsJP/ItFzVhAFTeVEjvqRjpAOapVd+ixY5U2CDb30+B19LvPMm43mW9Wq42uH2DsQJf7J1lZ3J/+0O1kTA7uhU3pXsXdb2uFF6c8eM3aXKhfVjJenymYGGu2Sx82CiX4a6oIS8eQHDNd7U0bYO2xzGQ8kNPTYDXAjC/tEgUWyo1Oi3ZgnTwECrXUiN1R8aK5C6oBpZsHTyIXLjCK0sldzB6QEZyYV39dHcPQe/Iz3r8G6iMO3+wu2ZHtgGgjrrcUZUO4vjqJh5DTLwDqg3qLXs4kBIMpKVLZXb8jSsWz1mCTGM3LeDADtPe5tbbj+Hq57/06pEgnErHAP9kt5dzmZIBC8JxdR5ZqmnXFGc9hnujvK+iaMgn1Vt57nraK2NE5KKqYHsRH0+D/989VBOqz6GbCznIJ0dLFasPq7edomNdYFiXnk663jz77+wpOwtosVSeLEybei6sxyxve8tXiur4O9I4cbMFIjWQkt3jcz+7taATagw9Ew0/lWkOHOy4FCi3n+7G3f/8ZUDrZyIFgXGl8Ph00Kdr0owHGt5HJGbsr+zLwBhkxREyxECoWzVkakVuCuqZIjwbY4dhfq0oSWEaVk9f+87a8kAmKF4TUwhgWoEe9J2Nmd9mkgqlmamAVvEpWMwK9g2FhiJY+7T6gwK8GYw6OTioXU0ntTVAdruROuc67WSmvCHeqZBbe45qPr/IBYyeh2ItM2yiOrNQY7PqkckiYfuhhvAgJxlepZ1FmDMZ57OzREstRAkT+hlUrToBudndgsIlKOGZ5h2MjM64bGLr5jQCZX/iew5gednMnVXFzjZuNu94GRucZ+/KZJXwXiByD8Ur81Ly9tmdUj3YOt/QZYqV2mjPpWB0SgIf9+/NFjw0VWAjwNI8rcQ5leTMo7zRq24HVF1nWUJnSAqttmxBBP9sNaeHIO7attVnGvBX8vLil5Rgb9SfiVC7QnVEsBjIBmCR/lUjqvE8pIv6IUxr7FXLzRCZV4/xQ2mXwjw0wrciT4zP7MKKMUVH0KXGO0LVqcd/28YWvZnQe7ftEMgyFytQMQsln5Du0Jf+Hp8KeBFpocjRuabEwfswryx4AU+rAGTp6B5Q83j+C8L+9MexxoUtMKpXtbRI+RQNLzV/TXjY1sRSBBpmZh/XpUXsoMzr1oeXMdO6Ud6i4T6g77Pkq5s814rx2ORM0ADHBsLL5PbkyMkK8F6JSPanf9bDDdAnLQZ9GT40n+UHr2GW3u2375T1rz+gw1ykba1o0CZsmterSEF/N51JCgO4zPLBIMQq/isS29bT+ZdC+AknBmLvazBCThz6oRsV5GdwYIw+PTj8csULflD6prsSMfTn7VNbzPcn8DUWB82p5pvish59H57SEuVM3/inQoPJbiQ5i4hmxNQw+XwHvbo5uYaTdytd04zcQwTpbCsMGJWgb8jBThk8VSx/gOg2heIeJamybTOkDu4famCTukS+6aCeyG2VCLfg6ulNByxZZiFWgvf7aHoLODSrTjjtiseuKBKyUFFOnAzx6nBL8JG/vw9o8i2gVxn5Uz5vGgBx9MMP7hpzH6Uz9Cr3AhjmRt7Rs41zmZ1LlptcaS9VehufYnvLErtiTldqhg9rmWHyfHKpIeGeQW1oabfpt7MmT+LXBhMGXItRKSO8kPWaUvGCxQVtPqfTpeBoghAZ7s3I8JvUNERJplOiYo0FLHLmSTzx9jrUTNjvHQ635a4cQtVtKw/xGzzO4VH9IhYPwSCF8ce/6g93X7i44ZPKHpjzJxMn0lSXR6MdSwgy588V4AaDyg6sxefQmAn36+VmvWaSvNYMIJqoA+F/VWgbZ+Lr9oAEeSA2ISqH2k3jQNtmbcSDAAjj8PgmiptkUEkkxIA3JkhZ3vPeIOiaqkYVmtxxeY8ynbk4JB4t2x6BknMjxK3UwtW/alF3s2x5Jfn0Tg3xg6TfHN5f2fULd+0mTRIuxS2UPmYOaAd7QyGsEug3k4SP759tOwf4mmRCRhQtyzxza/jxr5ecRlB5CqqmeDclkWfx7zg4ZzW/4nDrtoP/LHdNw5qcrmKviZIMQOSylp8flAAMcbl9rhmEi6VibjZqfw6TzbewkLKRVuH7VMK70Vr+yeNxOBxWcJUBoW93ReMXDvc87RB4apm58q0Ifp0KNPgO1DPkErDi/trjB0pnmRVxhWmbhM+Z/YVM35FENZdbJ5LcBOFsK9qs7aKEApGF7BAMwm6uBv8+AX4Tuf4Bq/TGjz8EbL+yWwXLNcm9dZi5S/1apIMXq72dKVLX/4jJ/hWu1TsTfaFZBItsnEZwtVGvjNdCUoaayZUWUTTdpD/SDsu8Ses8UNVdrbhYyD+efp4/GnK8zPXTRJ41kV2BRuRHLMPmpBxn9VD49Ce6pKDT0h0MdkmSE8jpd0ID32/l1hhRBsXJrsKUh6VvRA1xIbCShYenH0543prmV109pIn3rTmZEHi+Uy5d5P97scFeW5DfA11Qp2oFj2YW+tH/PVHflmHgxuVAiDwrM5FnVZ+UbMP5AGuiIDo5EtufMZHjFKYRfLi7WRAGRtoTbY0LMa4Mv3BiQLhZwc8RWStKoDhHEBA9h1EGzsmhzQZjhv37UO4MZNNDr+Tet0Ex60Uw4sxq5nNr6O66Dumj0sEAXjvq1NuWhc6jfacazvZzdUeqHxbncq3pdDdSUodzbhZF7kWB/DFP497ZiKRzFYsJZLRGrjr65UNglkl7eoutLLC4IvYT4ZHPoz9LDVXo+5HAU3bflEOIzmffFVy8smkceiGJ8/eECpU2XgYOSySFV/VdkKHMb35YjQxvQyAJTBtK8Wnph5xMWj7y7IAjyd4WEhIZN4qiSKvFOYKBUmY1koRVyl6O+AqzrDj6XycAxx5T/HOWm2/StA08BFd93So16UNzG2s2z9gGMCD/qkMgjdLDw3HN/y2O4fB8zqA+huMmmkB+/goi7obUYbOTB02syGfor+yklinb4R+CBdB7ylQUzO+ylTtdLx+zrxY9XfCLtUjGfMu9i6yt1POsZer1bAITk5yPC2FHmWyQG/dyCjf4UuMDmwm7pU2AXpSt4k0Lj+tuKdA1HpmoaYiMeLTSp+uN2TfON6FvOLQXrPcspo2OD7NfrmeifLnJueP6FsII3T1FfKRlOgNTfyZWG79u6C/7SiwT8BrYRIIVlYk3BwmR4eIIwb0ucsrKbkZSuiQBlA9fqdzOC5J2shaNpJB9Kz4JeDAHqW2fN0gRCi/z7KDfqCikP+AVJW22LTiWqZ1kZRUh0SjP8obUITJdPRpTJcQHYchz7u0RcMkT3Dzb81+z8MJPToUIqovhw8Aw6ZqlKaClQuoxNewKh8iPsJIveKUsWWz6WhWDxgLy9ngbnnqrfPWM6bATerbXuR8vvcxXTljMoQ7DSAacm7E8UG+JuBJ0d3/L5CuMCx7QtpB6YHcpqsnFUDhXAhzmAQ9Wk7UqhJbksJBF9FegPizz4JED8P42pj+EwQbieqVBEmO7o/LWRdxBNy9PhlYdcGjUl+N/wHkIaPvHkt7dK+0Vrwh9ZlCQnc+6EGisOVAs4JWCKDHClBxfcCuPLCr+k3oe4RsPrSYa5mT1MmQmPnXcGKABGg4A6F9zF0iBM2YYNICo+fvfTFjzYNxlwEUFR02CkvuGp1dxfpMyHeZZ56XwjJmd1iX8jKCphieQhzEKO3BWezI18MJgQwztRBptYn1zgHXL9tIwaOUrWRZCE0iO4xjWx1Y8PMkpIOAlQjZ3X2H1nu//cJkzuAkF3KBF+5toHALyUPJ05HoUsnVzNDBqmRCvWrEzD5gHUJcsfXdq5EQuXrzFtcHXUK1HvOsBwVPdZv2ajrmxREV4A6J/znakvsjY3guRNzXURMfhA2l9iD9YFtcFEo0Erb3sKsQts/5uUz5q978D6Q3G435wSKWm1eIy0vgLok3SDACZQb50CAwYdWfP+WMPV3qwkx/yWCdRmIoUoPAJGL7MS/O9fX0g4tpICs9s57woPMplLDuBojjwD+K/j3HKCa/F1/VDsv3Eq4ri8kgQsUNo3UUXT/UE5RuR5gyFZ7aV3nhnS4y5QMKnuC0Ev/c/px6yElhFsjSBtwEOSzCH6vEgI5bFizIeRAeZw/cLRazi7TrHY1C5V1MjbIoIf9yT+96x3a9DJvPGWGp9bKtQ1BqiDCQDrvtU07FfOJPb3gQ7Rt6dr/tcKuiZ3a6bdEnH3LNBng91GzFr3laZulQ0AO91czBnsvb+8GoqxKVKssoNji0vlGNla5lWf4q/t8G8gvIelhPUvDGFYLzN/C3/tKY6l6r4CNblla7kQnKu6CKVzhzoh0A4CoHRFbT8WJKPhWFCdK9x0JOw/2FV2xPhj9TUFMZgwDmzh+5S4xuRt4u4dLB9wes0QbpJn3qo3Wg0eNRNWQyDrMVXKU5YRxB0kN+YXKnzLW06FCXNllM6sd2G6a5okxH2c7JZlu17RxPhWE1IV4Zp55s6TiV103VeEHIMYnNZCsMCoG/LXOZXLgQItbYniJ6zPL3o++Opl+3KlEHmY2TueBpMyMPlTPO1xlnUCuZwcB0Cod1HNkPbLrlBFQS+Jbf5gw+IlsE1PhF9dvOgoMWPFM2Un7upLNncxnJlw0Yy2kzfN5uvTTxw3IQhJN+bhPYusf14n2yd7eBLEk/nT+RTLNiRSCo/MT6wLYzY9N20fWyWL3e4Vq2qK28YiOEjAEMQ5J3f0ftFvXH7p5SMf3pTVu8519kFN+XGFtrC9J7MWKNABFdFm4UWHX9+o4B7L7ptbmrgYzYiBVFmx5C1N5wKjtQ7q0NFVoPmJwokAIn7MgPHmIXeo8l4KxgZueSuFzX2T6oEDDAOVFQLtbAC/QVOuvYSiczaKNFBMdIBdEMEkf+qRsfqTv3AtD11GbcSMr+zFGUzVluPz63tAsMJk4IeJrJMwwWZ84iacWKva6YxLaKWfeB3NfGt2V1QZlLP4AXwWY3G/zp4GnXRU/36Bt5DlEem7uYixbAQeTc9+nM+YijyvHM4+MGgzs5kf1d28+llJuNg2KvlHzwfn6WKV7DBfPqrXIZRm2rIL1cQ4F25n/Gy9wAIJeLYojLQeqf8sPOQ4B/+UCJquwLQPXyrVHfeVA40PTEwXwFfP1PprlkAQ3cfpwrFTo+m6uOnADKV2JQmYw9p0zlDgv0653jCfDX12qarM9+xIiJNrW7KK6pb9vQ6JtLLGwqdVHmKkjzjwL6oe9fb5aESvpKemo9D+ahkTpYcIxmxrTfF2qQdWCS7H0yjVHEbqKbi52AR4nDrbs5ZTmBp0GoJNGWPEduiqACSky8kO/y8GeBGMeaaSEYbGUXpKAYhUn8LNIEJlFq0yb0MGnNMr94O7NTC4bD1Sen2mxywhNhdaO8NYVgy5fcPCxvQE7QhpgLX8rCUiLT1xdVng9604thLX4FVkKC6hbHqoV9DDmGwQ7JSe2tacKtGVPXSKETN1My2yC1lmVQD74qKRjzTkPfrRvvsgWKvlw2fV1VRaTNBrSIBA9y24e1tpZIIFRCwidfUJWH87LjLDGzh1+LLQZPetIFctHgFchIH8wXgcXMmezJWTHyl9zdU2ZnUpIsze7QyzWMHkeAp18K4e1cuVJKEkXo2CufhBrr69geOIgvsZkhpK/AHo/KRGzuUirTLtbqTHGzkKRqIw8Sqd/SUg8XjdZjY2veIlHvtzemI3KXdT2As4RckV5qEgLU3Hr33aEDbUVQ+hEeIosWnL5fVEC6gJ4JEaq5iPnFpY1VAaQ/sQJQ+uzs0w6WiD2oU15FIOLUeV6XChfKO4VtO/bDZck5uNZGR623BCqIBgvlt43qel4m2t7V1DVBMXXThCJ75yC2ZR8EvPp/ghRPoKVRBAQWmpNYVJrxDqKNlXgh3873GWE4e84mLlULi+tbe9CoFRAQ0D7h/wf9ItCB1NFBsDyIVqNmN9XZitXvRh60iaTevfFvC1w8ut1sJyLaykJIDggWwOmIuMm9zCrMabOWo/l1MrCn3ytO8T4vYj2WkUDDwAVLLuwmOh3cxp53g4Ht1LSp3oC73V+48qbIDt+P7NsvqJ9gkK+98K4mJ2IdxyG1OTpIpTzs5nJDRbtbd6qPjRIWwisaP6Mn7v0pw/+8FPbh2rLkMiZHAkLBUmM8MWxpBeFn7TNGTcECtbN91wdzU4p4OC2hrh6SgMIjUbrCtqlysNAc3upuiOaTz8rnW3sHwZh0tZ9WUGLmqfj8s3vnHd39kvizI6ghANa2YOJD5gV9ECKtqvHqrw1Htxe/JqYfNIfHfzk6B1EIccEmlXlhDwSCUhwQtNst79L8aq4n35AC4SPK6mHbGLFzYe2FWzBOETwTPMnQ9TUD8w6ZnMICWAxmDUlE7zWy2jZXGvXTBYLlkXqHn/LJU1O3nDUa4QPx3RPzDe0OgBvisSJ5AGGa/vpKcaXMNaxGjJb/ggG/HDJMdix55m047sThnwVcJlSuk5PBDNqZuzFXdTpcfTLPqNovn0/WKYT794tHN+pJ6o6qS6NzvIwK+vpKNQPoYO05TAb9BR4im0hSUQcv8CDsBfWnHRSeCbtO46r3NefcbvlcRdVcL6GoOfGjm6dsMjZCd9Vny01UQo3xmVXs37ZXx3djJQFqQ6KrI/6Ca9THB6flbTw3DF9MN8RTxuxSc/mOcJysZb7hRoacwhIlXr0f2gHfT0rmmi+PJecB0z/eIBLKjyN3UpPQT2Une+xXpABN7Mh/qKiciQjn0jhWXy7+miqYfMD8x6QGPGek6FETIAtUxDP9ANeZZDMfbcnqdHYIP7/zIcOwa3Ptc5GUhBHn4v2OrhCiLPmvM6gu8fo/Z3Sd6FoiU0gsrWH8kFwfIbRd0cZXg5TBZnBTHzIifL18Y9/N10HQRYTBJg/5og5+hREzdTJppn6MsiEGWJEHLTEDJGkc2uvLg0BkJgVyUAMhVs8V3ZD1sslOlqMDgoOOm++joAqbKpdk7jPn5d5fiHRCEAU/t3nj8OgxwzCUKHwhQQ0t2BvpFu2YFqSfyx00Os8Nl80uvSfvUh1HS1Lnh/v+QyM6/xWiUp9IYhwufZ8jbYNG/SAq+sbC+HAteppUqY529saI+xSmBQ1yt3TFDczi3RXSG2qBp18T1qBTRyW9i8xskl/2RCfz/ru/ccPNuZXcaEomIbBRnal7LUYcMTb5erRK45iJmbDAQZBDHRtNLqLEGGKnmEX8TykdjbQ/ufVHNpkEJrZeScJD3QiCIuAr3hLz9fwM1R4POayThp7UpfBIbg3497An7Fk/MTVTldhUqj4ZP/2HNrquux70N3zgTEJbcDsUEmhfm1D4HDZDWPDTli9DjOetis1JoeLJP2hY4hl/vz+VgyU7fbFraVhbHpBMZiuOJyIf8gos/lbgoDp9Ig1Y0I5/Zq0U2/BnF98d5rejVQwQ61NpiIgbyT5WNpFQuYwMGIUPnbpzJCwF+lqBJQm+kjLXhEN9VjzgA5flE9xgsyw9pEAodCqCHNlmqemRfgw+2VTzYDk6vdnjS3Jt4bRjXVU6FCPUcYOWiJnJ+ZbHw7JcYcfOin6tV+tpwpen6sfvvyfsAWvQAfaF2+tFdF35rYUhRcdkntvg6XcxQEAO0AEoWiynmcjLLC8BywnGbQl3dA1CR5SVsk4qfHYNasWPQ7eUtUBm2kUMT64WeM1eJjDDQC0cCusaxyyN4EVGVHlafiGEzIdxQ628POGL2PE6oszVtQCu2IBrXD30c4Te19R9bXcOEGXWMk572TsN6nQoxa/0xj/TCrBcYSOdQT9Skr+O+ZblLutHDPC1rMZWA0X/RqoeUfHKtiUfRs4ggGz6fKJC6AT+Hmh1Avdzz0ABcMZ+ZqAW8GdKohlRrmC1nTZH84LZr5bG19TJE7FVWVdmaBBELoefQceH0stf8FYZRkJQsasjz8UxXeJONqL444lISde1eqNLtZTycGG5Gn9i2A0QDFpaBCYZxM03fjjs3rwxR63AXV9Zll8NnMXa0ro2VOUYj5CD+PhSIZrnzHYA0Y9uLzlDiuGGumHROUNF3OcJAYRYwgX8Vx1QK5z8lWQ6Se9lFdcDWNON1z/QJab26Y8YuV0aSXSwjw6Qdva1IrBvuu0VbiaoxLMzRdLc1WYb1e066L322hfkdTwtnszSnCnr8iXtyaBCWW1X2dsks0L8dB5xGty1JpzlwMI2IVrNOMkU4+ogL4VR0im10kshak6d3hWamjLz5374mz2u+50VD3dwzl8J/9JSmrdfUVIIjmwLCWMIg9uF2o3qyfZ63e3Jo/DMWSZz0rGCpYuWvvhFPmv+tD6vr2RqGUx7RabZDLUMCWz9exjSJCihjJhXC4PwPjO8Z8ACLRrqj3l5ov75w6kCyIwiRyOuwW2EQ4NbrEJpit/FrgZaYlCFV0w5Gr6PXuFc+QfrS4nVjRl8z/ZL+u9hWY5IfbjhqyFK7HKpibSZENmTSmzY02GfFs5nfIA9VkFQpbgECNQ8AvBwhK9fmHJ5AofsyqLKZ7SB0e/zZ5wOabpsBRtga1LsRXlVgMU7IL/pfsZ/XjFYmiSnIjnz550Y5jemiL69U6KNhWwwCWrbWDk40Ur8dOHAteR2M2YxyiARfjAHIBfhvkKHQpodmoXyaOlnDUhVTq5thWvmDVmh6WACO6DKZPyurLx4vDds4M3oiU2br0qyC34Lg/bOLreYTc4Vg72caMvM06gdsyekDD4CSrXhuQ0xJKqKc+KS+Mr1upPJp0WUcdv8BvFsyfEy4fcgj2BKjU9qh1XwAjxr8rqINBknOJ90n02udhdRoW8qAE959u9CzUR+mpVTUvdRzLoltNMvddHDBWI1aw3H0BQz25rfWAofJ4LuKQ9IotRhq6gSUJudijAA0Mqd9N9hpD2vbiDxqppZCj0D5zG8Mkxlmzvg6TniMbGvIWaV5Bz41WAzHOp+dXLmHKL9PojEXXyjgpjr5hGBnpALT4QHcOX6xSvELdA7YfnRq6vrTvcFA+5eoVG7mDp/rEsimyetksPcAw5cBR3aDnB78A4MLcc3qwcatENA6jTXe6V6P/cs5HVB99FrSiFzArb620iS6jezh1QCpEmH6aJuvu8FfE6QHHncR9/UqDln6AO1v/6PigwQXGu9jtPlRk262mTJrYeC7QGmftOfcqhALk+i+5Xz6hfFN82px1mwktr7FpvC495ll6NR7fKzxtXNgFa0cLWJXPZ3fbSroJJxyBOrIpAJ9SGfe6o2fDPHVWqH6Fy8pMvos0OKDZnuVlIaerFwDD9zVT8gbizT4+gQNsTHyVOTkgUjI54+X+RSVATtoz9OYnr8zMuR6rSxyBqt0kmnKi8oVcdoBkYSDpDjUD88tGgRxLnwtiom/dGQspf3HnRbuKK4nsqwGQITQ94ZS8nm27B/lp1b/0ouCZZU/ryCLuvgp0Da/u93wf6iL4ez87a13MDEKH/QxL8tb2sP9Pfv2zxOoRrSgwhNV5i883bDABD5FZuODke7C2HELyHn6XxckY13YlPC9kLMMsCl65ZoWNHtZBT53IMLP6/Dn1hCTCd6gLz74b5K5LFUCukt8exPslVKWUaL7WEhLTseM0swHHmq34FOJNdBujvISKA6nEA8dDqxeHc/QUmu8wUkndQGC8sku7OyVW6dWD6ib6vkzL8aRpf7rDSQVeZbLI29DUz4/AHzLutMcs5PW1dW9/wrteY6elVODwKxlVnh9pDbqDmrdRkKo/0M4q4stVx8/tR0lbieytipwC2Zb1F/AL01NDDqRo6ADURpb61CXJ2DvHLJHSgX1qkrNDZJz25eUGkqMmR/7LHSABLRP2q77KkJRmzCyJbnuP5uRhfOJfMsQWWSE6rLFOux78ETHTT7FmBPavpXwIpuqdq0itBPIsxOe16RI4TNkcTrGu2GW9x1+zSR5XYduvWghoF68IX8HJzA48sXOsAp3sNYdv9xM4c0xdQejTJBmYwebLLs1+9aawJmkJECFBdlBR6aoljmAna49qSJ5bX0r903Fx0sqZEPOXWReLp979PwuVuX5tRQ39hTYnJogS6pP5GKJF8CFs1NEbdEIK/79EDdZgWJjMYgbWNYoTFpMmGnKLUt8/9/lF0nPKRZ+yMfXnv59y4MnMZ7Glx5dUyddQGW9UcTDQZRGDvKCIebnsj0RZOEqtsNeyg4b2kXgTVoFJ2mHbOhRiOzLp/Ddi8iUYBrkB+CefE3C87QpPOrElzI95Vmh+i26n/gYANXB216TXqXTdP1bCgGHXUzLGpQgXv7HDsHwGGT8hOYPG9obRa2gnk+FRCojcOfxEr1zUsGHhXyj97vwojOKuvDDblMoa/xxaf4v4ppOD2m38qZFv5LddJvlPry+oNwnGxdoDTjuw+eUaQrHYM+N6SrjxprDEQ6qQPdRVDfF0SIevIeb4nJl5SEzb0AM88cKHp307p8emscqCY1JIKL5zaXTjL3mezk1ZIqlURe40vI8EtF3eb/RpwNT0aJacU8MrcF/duNQi/YMgE45G85mi0IlSHJitFajvkObG/etv6lTK4tOKjFQKtalh4Q9/Dcn3Tv+YxJ0zajfl+FKcl3FHFuC2+WYsQMiC0pxytC2XCRmsJsuam3KrPxixSi84DgwFgnix+egcD4BxdN4S2EkQPZ/aYWyBha6DpPE8vhH4E10DAHlC5o+8ynbuWyWyPXjVqyuKlPM6ZGCbPg6ST3P11AwBBXkLaCRb69Sd3mgk1WGMB37te8OthDQVznBLwjv5LtcEikrTlEBbTdh8/ftqG8f8SzPfvsh8vdIca3dOVdQhDwWbBsxm5gVhZGIaOsMAyxp7QwA+gpT5GVmCBZwTYzqiOoa51yek1BBX1VbteoEvmjw5TbY9MBZd2YPHo8OjWAXSjq/UiY6YDiacnAOPYmHmxTfxJX6kU3lmFW6UvA64we61MAFLX7XgzUb5A6G9YiPwPLq2wVFn6hhyp0ZQfxFY2C+q/pkWHK2/p+ryIdk8YlUXgD8w5EOsP2jBnV+eex/PrVVZKOJzbsvpSPQeVDspZRFAT9vcLm15NntI0Ryenb1VsbZYJ6EOilHJhMcRoi2BewGt9DpQUf6otEi7lvJzSGdh9DyXD1T7w8hA3B2KIBkafShbmjY7m/RwVXUTGATmBBKzXfZDG8fudCd+3RHLtojijhihQYOy9JVdgDVeUEVfOQgj2HjMFiAXumiSKQqM6PESRPMwXmsWX2Z7cf9h020tbgtUEa5LZOjt7Z4z7UNRVivyxb8YyJnl/2KvUCkcxAWj6fZmnbARFiZBVTp1OOsK+gyisfnpT83iGYH4c8/aJtKtASmLRlGxCwyTF3HGjL3vtQ7FYW+54KtllTjQzuy1XygfImVcZ/vmgqn/9ErZToN3effyWoi7iG6LEJ5KOPg5e6pKpyNd1inusORAmofLcGtqhMbO2jYjQYJ3OXnKqoUNt4OvdwHQPVLLhuDmizvfvbZ1y2kZrVgv1wEZzZAySDVqWfgFo/+g1VJxiCBUiiqw8iQGMCQdYG4Ht1mVneESzccXeceDJOXFMzFw4gcaet5nLy7bUOMIilcng/Hgwh1VA51xeYQq3+ZS+IZGk9pE2azh7C826rmkDeYl6Wc+IicgZqsvW35minUcbL2PvOfCD65F3pUhAkz+2cUYtPplZ6K05Rcoa03MtirdIEPz2SB4tLqmstEs8WNLxEQyHdTG6qreg0gOyhr1tXr1Y88Ja4GeknAzYwagGGbffrNaBMGktGYDBvjiIZxy6GffGJUThGqtvtQkhR5wMOo4UapM/arGIPpYeuUXqaBDrNMlCDHprNFWlpZ98yLIefSIP3pTwhkiYc+7TY6q7ZOStJzHGwtgGhFwklVEjIsFeoeuW2708A9uhSV8MEqxrh9huDtDsa+C1on8h1zFg/eSTN9ULxKRqTXGbVvdVewMqs0OMOig8A3ysXHCh9m61gHqbamNIgofXzvfqTi0zKhoOa1fesjQvm0oSHKg1IbGQ/UjhxeR6Fq2pLSGYlsK7+qH8VjZybRAEIHPDw/XqkLs/jdmpSQIWV6mOjKtWOIUdKyDJjzVqDRVLbacZ3JNP0L3v3s9q9broneP+2avQNHGoNfy1MN2tdEBZu3nWMQuuiwhUj/M3WpmPnOlRCyqrDkT5TCVhJQpv+R733INLZJ3GyEKXrlKo24bsXqUBEka0+bWKRIhu2LvMe9ekDbjy5hoMcJ+vWcd2HHMUqNBeKINQeqC//Z5aJafk537dW37bNiLi41LlkfHoFzU/krt0JQFIc4p1MUXg7Hs7hqUD5edtTmABg1aLjLizLUrdpopSoROHJYTNEWLidBcVTDQZX/25XF4dKrztIPyskg9sXutUjpe0kM/auef1qmmgVOY0e4NhCeHW/vVDHPwYJVgiSo/vOHVqsmenPov0NAvwJLxmcATLfQ/agsnXld9B2z76sX06c2Apt92H03/P1D12zCSYCh9fLbRxnYV4dt8RgWxLtPKOlTwX9CnGtvAtyjl8XYY57udqlB4NbAZYJgCuIEzk8AVJpn4ghwPZYG9JhQoS5A4KfB/rfjBR6oRI1cPyjBGBFjP2SY1MNJTiQ9BNQJ5XK7Q6dBoUwPKrKf9/Esfjqc5Q8r3VSAtvmhUVO9H2umHCtOXnHKJjU9LdRIblcbTdpvNV3YZN/CkizJwukT0iXVuomtA1ohfk8JyOFr0dOcsdNUdVYEvm0CDf7pSMypfZClly06oWObIKWB2ovIkmJrr6Bbwo8olE4K7lVcMx+MwtUiX2uvFr/uLt4s/xInYRVxf39gm/QuhMfm26if1YKOSytDg/XDHe/emitjozyGxBgfMsmjJeFurOU9MR580S7ZwR7sHVX4lfdPzZj3OB38WXyH2Au5So3lg9ltyj6xQJWp7qWGb7Y/pDCVkCnRgzg202HoLqUjnkdeyJGGUNQKoSRnp8zTNPvNojtjW0GW9VxLhqi49HNuAm/XzWiwkuVcg7XWfkWVLggvdLY8zsrSvGR4wP8QbrBESQmLfFamDTl/pNbUBimIw6Q0S3FUDSeKirDvBK3YKL7kZqFhZItrwq6L7jF+F9ohYyHE/cOt66ml05RhZmra6J9h+5jHX6b44TogjvBbfg+p1xBeKpjlXqg+k0DmYcyFz9hiKfPL3ggmnfAd0kwRIRt72bmn/1ohuK/YrtTtmrGPYzeLfXJ8O612NkPPdeo5YT18iEYYaaGe7mmEBhjC8+B3sjhMaZimb2feZyV0v6WT71/VL35b0JGRXGfTYV0qu36vCmMUu+qHNsVtg0gKVmfV9BwVwvSY43noDpWLPAhIe9i8mB2tBF9VmN1AVzLZ8XrKxxRty84ANyMIadimtaYniFeb6EVBHaOqPmJt5f1NrypEY3hiFuIlo/a/YogLKan2n9EUlf1XHowfOQ8R1h97UPM++/ZM2sYHXFKXk1Nu1K1E/m4Np8+jEDjLubqRR2bKUuM9bcv/Hc71WIEieZ2974lFO0lsFloopXqRe8vDQ8iDF6Jz0mGJ/0SZ2M1QPSYa5016EJp/KzZjUMB6wbHU7KPNa5K6Xv+ftfZf7gJ/NY81z547z9FPiAnQHCav57ZQX6ZXT189zU64I+trmbGtMVDLEaMBAmnWl9rPaGcQ60qRFra+X25lvOzA84PrSw70TDM+L/7gkipziFt8lg+/seHwbygv4qjKml/C53Or57x85qFBYbjt2NfTZ/zZ7LHwaPq8UOysl0eh/XLOnGaWlJKt/Q5L1KFucuX/YKpW1FG155Tt/OTfzx/07QurvU0ZbRipNqHlMhtBklmy4pdwd1YXk5B7sI1KhNLakdoxn3TUnXDw3/stkBf3yZP2dUOYBz70lm8XlwAhATiPdBl92QRZqUuXCAfrVVLz9DB+nLGIPee9sYonjVr3w32ZI7bLQ0z4t3GGVPbXlGK4k7UB81ECZviMCMHDamxpW3DF8j+/dAnIMwfgfeF5yweQvinOv4V0TdWtaMX+eDu7UKXDGGF1x1gDJIQcIDzmml/zidJ8EeYJxTpc0rNLWobq4yq6H3I4y6U7dn4zfEw+YrNGerPq+thMCbuxNMiE8JUsbdro3EtPyHjH0kpgDq+glIgaIXS8RNUBXvOcL+mRUlxT7115hMZNMcCaJh+H4Pzr36LY/InIR9VE1iCOvZ36UZpYUp/aQYMB1j+WBMCYwEByBsBSgVHnQK1DgMVlxWlOfhFoDNLZRrYQS9iTgtWBB6toSihmmEjbM5Mo3fsqC4L72/oPdTCFdBtVSJJr2lthRpCJuscXrfYqrERYfXorBd6MoHXgL0+MQkiXJPecHHyCo3CVZEzHcBgPNBwFSto9juubSwgytnGlnx30r6MdUy1IdwrR3HBAE/fsWQWL1rRZrQZCh/ziIHXVdvSUp2Sxi0tN1NmCYHQ3H4QcOvGRRuas77GblRNGraYdVgKdmyggZObNClFqXdM+iLxUjIBzVmylAbOv3/SENHVh3ukbzPDxOWF8b72adLvOD+XZCG3ztmHnQ0gIVjvJGBTM+ueWvQ7qtq5vYHzg/D7LpZ9QAtuOX2COR/B88blZVxrq1L1LfffepztBhS1i1/xDGLb+6XIByskzkPAHMHuWQtePQUYJE4SJiW3n3VNw0wTny4VY1f+7wokSbCABVV3cfi82PmRZcOpelEoilizVOdC6GngYnmyMJiWtO6yiAzfDp9R7U25FFet9lA0DyvS2F1g8iIWWVbxGMQ9vHSpJS/F6ypz4ZAiCEnakO957wHf0C0sdAqznZ2y+Y6zFRie7OYovlJwyUQOXse4OovIc7+9LdXESf04mtggSd2zlwaFE+ifcowtt+uMH29fKC1SJw8upcBWAV6X0EGeKSC64UJ+FBOy6AWTuLI1G5k0rzDd7ZghAVRTYUPvv5zuk8N3x8YVlWgXwhsKi0DwDQl3yOmZlFlZR1jaf1DRmci2FrLSa8uNfUyrT5oXZAge7Ao71DNTdoCcB/uZTdDSjX8wQ81F29o389rxkDVeWNfqWOQYd3tCLT/u9JLjlPono7x0qZpqeBcXZ6IAWKwTbyntw5JARKDr24dCLiZteVL7Clsm335/U2xNH52wRQ+fwBG/a7PE1oU6Swuu+WgBVP3JfmQu1AobWa9f129DeN88BR35nVRqoqedEwZnesqzNl2yvKbj7yrekLKxsvtQflhqFuof8tnvs363OBQVFPYLf5M/1Nejx/39wIao5OpKT+dKYOVGbpb6R1dwrqyR7W7AK9d+e6T6PmOv5UoHuwdT7S24BFK4kKTLe9UAnten6S1V3WGlS5jYoLfDFeiXQiUz5qTIask8Gw7BwtcRifMv4GqGGhLwBQGGHMYuPBeMmbS0w2bTqlHKPk/Pgjdl7gl2uARUUfLP8kRep+qegDfHUCSxPF8OjF82V+mWEPjA/s9cwNRylxsHlc+XcCH6bVBbtr/GeC8J3MfuZ6LfJvBCSEhhNVjBSBuPBhH1xUEcU7yKDC7RcGDItAHfQ1DpYDH3QbE0mRycQKdv3+WQsmTi5e59nBKotwxDjC3La1b/niOQS/lgjdQsWM+JD4esYzTsiS6SEdnwlEMDpadY0TDl06HHy3L9HN1U3VZB2MSsuoFxWlV0Ph+2Qoifhr8t8OWdqEoE25OOktsuU1JXjhhUWMsY2D3nzBY+yf4H/TtXqyATvMRoVwn7H+lK2FOiJR0CkF4+2WZX4zZ1l2pEUec+V1V94gu/sm0Rm+Xoo96y0GQeaUOAdxezwOPK7Thn0dhNPtav3pCGKn9ix9tpZkPEkUkxqT5A7nRQy0z8798e2lqnk8hS7ry+TJR1LWmjKRc6xuflw5OLFnfIld6jcfXP17lyAd2N7FEkTaYTv/8lb3TfkJPq1jkSBfjACbBcwQ3KaZ99XFLKpmPfqKSBIjitnC0M8J59Y7cvJv5tkIesW+BerBdNuJDLK21BFd1Rb8f6WINGk+Bq6EQL7v9Qwi4NfbCYw4aUFLSvJGJIVjxDc1fjtUEqI74y6jvc2Qjh8d6H9B8xfWyNBrRaOpCrKIcWX4rSoZDKzpjbUj+bZRLLgMfu74P98ihFZv8VxWNqrHlndERJc55pdG7pzzRiqiBUAhySznVgq3dv4urCPtsf2BcTVsMZdLf9CP+ce7dSMCvutmBpVGG7INxMD/uaFbs1JSf3Gr9t3Oyl+dwqxN/hIzgye0XnR1s5GCHvryTV+R7ANz58B9PrOCBSqO4CEgvHYryM3Ealp+d1/Km8f37uOKmqqmfPUj2Kzg9fvIX55DhCsmbLcoQ04B6qyWWV9BxkwCGgZA8CtRHAh15kqIcqXk6/1C9CEw80vSnw5dBuhN/rDtLwoOG/B8TZs/35xAU+8KP5COXdd87hYcj3wXZ+9m9D6lrp+GSROoExBZ0UvSYY3Sp03ip5YKTxLsxZjSI17r2oqQ9w43Sy7+V0wUEs466pvQyhPU50ioydjfquc7XGBLihdB/QbJPGULBLQ0yAcTRFQCTUO4o+4w+3lrRBHHMoSIvBaPPXX/Frqn1KovhplLpz2PQZkUIKI9odNi5VIybQTOP8rg6rnWSoCMSU69sfkZuLuowHR3EF3rM+fk6T3PjsQMKqvLDnNFuG6YhIva/x9IFbiv9+w4aw2+iSj5L42AXjFk3yjNKFmbOhwJXU6peD2j8PtE6PTTq2m8pbsf84lfj2SPfEdvNq9/umFdZ1L0eZg0o4y/BiKazxpnTxFdscmisErhjEIIqURc/RZrdjIqWBGzE0jcfsKJWg87LypfUy9su3xF2eaAQc4VDgeuv/uHlxq3+utxDEzJmVxQiok1wsjT0vtNNrajLc/0KmeAAWaBTpP84fP5xXgW8fEVlm8hctd/3g1naNoEPo0cCKs35vgfK3eDKERLEjk0lltWJMJq/Wt3CxJnLFeMlygrbCs0624l00lGtnyq+9+eQLNTJJfMjfOPUs1hYj2GKzqNeDo83uHclGR7oG07iPhmJhXfwCjoUTTUF9xte5+pGQQfSqAhqclX6nvN1tgfBzSO/7WWnsLh5eZzHDKRmzGM+nRUoroD65FgfDW2PqTznu7xlUI8xhU8H1F+l6/Ek5GOfg+/wscgqMA1njJx8zJci1VjLHHhWlnCUph468MGNTywNqdCx73ZtBINigvXUbBp2SCCjjK2MuslqoUhJ2rywy5em26V1z5h/hJQqP+rkGJcMAB+/H+h5eAlMYkUUoFoA6dNckvs3XtREunNdLwH6fH5xccCIUxJ0BaA5UKbcbpN2JBzIk7rKqZpSuOrEQYmIyDoiRqYn6pO5BDnWPOb3dQVrG5jHKM6BGv9v30qNysqCMVYLW1xZWRhPEYocUZcAvsUjMXplSCNVPSO4fS+RByQ48VGIzLI1QjdoBgKvnLOxUW7hQT0lc3DVMWR2NigPmkI6+9accj7GWF5VpqHkPJL0wb7SryH/N8CgKFFlptnmJMEdkA60UDSbT3OOqWaH6i/1QQUVb6ngNSWPCCge/cRmtfMPgn7hgELtexctADjiaScjFGUUPcUp5h5QsETqNsO420rgkRICnNntME+8877n8LhiqC1PWRIY90RMUHVTawf01g8AvNqSiYgPnZDMdKC+3x4DB3NMvntCl9QaxnTtzSgtXdDUjRMiLp1AqGQQcRE0IXtY1SLLnx0I1+B6Uuh6x5CG5H9G/aos53+4Oi6Rxi3ZtNug8Aq+mRysdyxDFfvpA4v2W0P5rEsKYfuiaCHhV+Ze69vXduroupeY4aFYTTHkHgl4utnAjIu6AtCbImB+0K/mH5zmW+KdvJm0soL7vacYRK04SaR2r7Jac3if7EE80+YKaAab9kGM+GM7IeroI2uPGQkwQJIfqkwGUJ80JVB9xqhSekRT7TNkqLAuHby+wQM7NM1npc86AI0ZuaKPjgpDY7DoIx6dyrtoox8XyjgMqanb6l3dfpsQ6XF4mGLhsZGNOVHAIktwP715XBK/XmKFg1oygKJZq0oq83K9IjxSRVwYg8ai08AkpUNeOOzdefKRwxk7XhTLhGT3jI6niVeWBrCqBcGQfm8wRF9iGhb7aTCl3Q08Gd4fKeXYVO3NeGdiiZ58vjSjfWcy06H3wZv6FvnwhI8i86XtJQiiAfaBLvM7ce8jLgGJ5hKN5gigV1ao20efgmlXCvjBehQtEE07KJaqJUEm6XZbBIm5IGcDDUYIZXx3gvdXc0+iLCCuW3GL4RD8PTYdQPs7eO6Dh+2UZbwuspl8hr4melXulOBBtU0oZjA3TqMYjrLpTr+PVrhiB7zRQPEvmHn9M/DTk7fIy+qU9q6MZQUkeFEFzZx+diBd478gTFlabk3f5agu84CRTCPRY06vHmyOOY9IpMpHHTNe1SvuQJAz4gl0KD2pp/E6mpeJ25Z311lhlfPhI2CF43xOfDxtIc7x+uuavLKaCXvhbmpxqt+whL5d2XWm3cGlCU+GFE7Tuh7XtjLSqCPtcKZZ/rCMWRI0oDaLJzw6eN5v3EL0nI0bJQfeWXpntsWczAnx/Nemr53UlRKrw5z1WM0GT6EzjPQTdsL1UQsxkW9TxSWgsVvqOvEGxxiJtNBONFrJ1QxbstKyuLATTKA4slLSfQAMz1ohzqCisKlBz4JacwhdfGxD2+i37Lj5lp5+MsAUT1j+IE/J4MjxfQIQ4qAq9nn+Ial0h1DV6esq2l3/QOO1PBlKN00nJSTW5Cv0Ncsh+AJ3sh4d4zoJc1T7VQjvthdIY5n7cfrh4FHGvP8FWW10wZAfWV7HKt7yjmI8Q/narYJuGqy9QbQR741zp4dPjYX/YD3IAx0aFXlAu3Z6AItKMm2/v8zIYCUAVl0bn1QLpPSaUEyk+9ZuN+6g+7iqofUFbEHbkvt/AJcyNlukye/U4i7q7XwKzJxqd6IGlVEgFn2IckDhJXzaCvTtJugfiKfUqSVpR7Y7d4wqT19g1VfZOlgiwu5pv1CE9y4XzncQ6AZydAXg00Ov2AFJKRMU+toRbZTrFjmdEH/VlPaDR05hJqLWrZu3rk4QXwNisjIEZZAO85j262QucYnhmK24t95q2Ev7FLOy3vjfjxvhwh1oRRoD7dJTiksPd7iTSe72K9MmocTRDdOW1UobyKXqKSobUyR7xJxajNcI9hbFLPmsarpTi91uO9JodWeBpp4b8PVGWlVzrrAwRWQrnMOz5oBvmn391KRyMG9ipIl2qwTt1agvYJyahfIVARkMSgwBG1mu8hgdk4u6BAh9BCBuBgXEpHJKgDJAC5tTkUplJ1UtPV6YVrCmfFurDF4YakMJQliYu2bz6N5AY4KC9nm0g87R3077OKz7clmFpI04SnaYCOSRl2sqhFhjYI/Iu4OPzCVkLr9hqqKvpOWC16d+N3CykJUbJCT4sOmANdP7P1m4UNB8zWJLyth/KiStE4WoUjNCA4AVMNuxWhGnnn2VSTS9W6QPnC4vryWXiVAg8F+1bjK5qvg8tr3zDrTCjaDJthMVTzLsng36gtkFRQnVtt/EbEqz3gNoszojh9fLqWBUx+9qPBfW7yKdKkww1esg0JIZ2e/KY63N/pG5zg6UG/muYvEEWgheiwUwwHnllB/bh3h4yn+QE4uQS5Wrq63pGjquS7P7WhQlTz+OfStNCtEO54lHOnn7u/dSP9tj6k387bEnzZj/TFvGOsXklRSFWj1SrOuH1pZhI3XtoPIDvCY9KZ1OM2bvqCyVDRuDplJUK+DB3buN5kKry3VuTCyQ2Cqi8u+44/epMjUYEJkZGS6ixO9KfS4sJV248MspgRRM38ztCOLt2RqRv662GAJopI6Esr8ndfX4oIahlaR49KphlF29XyXhVYhdENYG3mFkuaqK9SwNCT29HEiS9mWMLvosG3MQQ5oUwFew9YRunAvvBQa2rZmHm6cCmeFqiHHwWE5jJrEn91gKXV863jCVIvcJ03HuK/oiXhWaaidk+jDR/UF4U3nw4KKE6BNyE+52kvBod9ce9S/XJW3XDkWyVRWOt9j7Rwe9N/H0LizwWfxaMEXYz5fyL00CcX+AIdGUfvmEGcUn2y3vIo86pnDySKdRBsTn7GL//gaB1hYrmvUpGQdn/IDgti4/n6NZTh62hD7B8Db0RabEcsUWIpuayDYhU1D8MftropgsdANVYjq+f9JTR53mx2JqyoxAqlOWRMd+YS1aBywl8v9MD6yYyhzHJRpEhuRfh+QRqlsmKNn536m0sMpBOeeDOnHCNLrSFMugov9uecrnoJJx9bTPWt+Gy0LMVObm4XcOXoxaHoRg/5XmxV4oy7y8TmF7hVmvMzJbmDGV0tHR7oSVaw2rZ75XSY/Sj5FkSJctFE2/VQgZxEfuIPk3hwRxPRc9pHdoJdtvbj8JK8pa8ZShgZOzkjFwHNwgbKVzpc8VxbTw5iv7NtwYccGbAxnf9WzBxq8fin0nWcu/a+EKPDyeLTV7etNFSmLHnmb5mJShR/I5vrDyQSkci4+9nCBsUFEypPhU/WGlP82u3ptl2GahC8OX0Q3zJDLohAoGV+sAspiFRT4bjL4ryR19glae6F+yIL2WSnU0PVH8BaQ1hhNYiPZREYTIQGqPZ2iGlQjaadL2u6Nj2BPmKHLcEv9v3n6zxBGQIe0r11bVgwIy8uZUZ+uq8U16O8YfLVIyjirKxEqnyDje1vPwogw4OClcrMAny7j32veTQgThhnZmSOK0ZH9zE8hDBsIgL6XelzX/+QRJ+irJ7hfrIQELDAYJsr47Bsp3ewLv00wtsQs2ZE0xB0qctcLEFBZwmDnIQgcxQTppAE6yhgs9hsOnoozADAh7PyC/e4W9MFxH+Dco1NVQElqm1mJlwQGzpi/vA6fPu47+hZDkXQjYnplHQiFHpJ0fGxSIHKSh8b+gPZWXN7wpS/6btdXbu4b/RCqOyTE8sxPRcUG5YmSEojEo6P19tAiGd7LIgK/onletZykOP30H/zdgiqOP/eAFxwJ8ODz2PzBM5g/eUy2IXMGdAuhfaLajb+nl97BZwVchFsc1Q8IHpmmiT2ipKd/Yw0mgxqVjxu4y0MuI1yUd9eoDLvlOaPlzxbMtO1Baqb9xVQ9DOCgKr5wlaCxrzkR2jebJWDU+xd7Vm2KMIIRFqaJm1sj/HZ24D46jsA7OEGNCcTwc9upeV+655L9YgoK0z2eWdfKjSGb1DY6u4zrePl23oRjDKRVoYzbAGoG7xaopGsK7ny4M+PtMmNvi1PXbT+fFQGDl6SICKFQCRO7psWizucQCi9P/Aw0U7oYRzvlUsNP6WO2wo+rZD6qomreI4DzTBCf3j99cHl7/h1Xrr3SF5SScRkhHYAN+gU35DBmHZfqY+hjFYaRqwqv17MKb63kCYzDQQW3cHO/BqcZxG2wQMQPSmj/1PUyjl6iA+1pfNCut0Njj3WQaP/JOXdY/3kYr4id4zv5CQWFdJJqHDox8ol/O9iEBFSu0cSF1rABkjY5C9XHV9/oS/1BcJulW6TNcjcnw88EkhYdw9cTtEzQpVvkUu3El8t62cBgOjHApI4AA4EIP91UP/+HLS9yqCindA3uKudst3Sx36Pzrm2TSeR5ZwWjAVFLmwqaOT76om2qa0dbsCjECxkOKsp25dmKk9FJQahFAOhO/mEInmKUw6BRb6NvLJX7MWBSDHNdxBlx3/G5f1IG8pBtlmtaXjnobVXmIYiiUFKJ5kS9j/I8i5RV/e/c0f7wHqAl7mOC6vsPF4zQ65JRU5HJcXjCIUf1LyKBggA/VC9196ZYFFpMH3Z7mba45kLcK4pkGA0lnrCG+6vmo+MRPLd/kKl2rqm8j0DOzs81UoWDycCfXhxdFncoUcUD+j+N5kJt+vxzp9vARvHVVI3y/KeXE3BEWpFSayx+NurG3L9ps0xionZK4bzaRU/xBb99YscUPDUDnYMroFeIhpwD/wHxnrdOsS8+gRfz/lXdvxT29J6e/J2YxG5OZj+aOAeFnusflTR+Xr+b9LrVNelTdrG5DkDUyFZJbjOlyg0rXDLJ3Ab0yrQm52zTAfAL/LoAEfnEXZU2qp1wWvVKbsQHMPU5/znAgRx8UlawBboYHwZDZtEl0zsY1A4pqgOAReEAl8e7i3RjzI+mCbS+Dt55fKkB4meuFliSh0b5dC7ng6O3IUEumPL5rBqsPGHPGW5Ng5zR/VjJr371f6P/NSnS9KV8ifEpXKdqwH6RamAt4LesJLD0VNceTiaCJ01wqrYqDfWuUGD6H/vNQqsDO4mAK/056tcFXPJV8HF+sMk5+X6CAxc0vfw0YCWt2Dc0s8rINzhj8wSErmNhH3fkdJ+3b7aOHd2ProGmaZOPBXjxbM9buD6ZWtyH+Lp6m9BoVDswotfi+Ao5cfBxxzMi+QWIR7Eo1g9GksIbTxT+xlg+K/h+jef4L3h1oqEJUgk9ONdBAVCCeGi6vLCrSCsHg1eDjJTj70ojUzMqpD9gGrcBuip2HADCAJAPW8kw105mhhqTMzlUnrmQ66F49mjmm7EcyujAo4nf/7TX6lzMeK6OlVZQ67tjkSIu1rE/JdTc50PTimtCxJTqwFb8n6hhnE7phvQ19pbGdOl0BJkAXlzL6fqiLTbbLXOKCB8xwvjhya8N42KscuCQW/iD+NvJoQk/8Nn9UbSrLClB7hiesCQAfIDzL2kfHh0KM1hXdWxkIvTWUupA+diO5mHzfXJ0pSVY3rvQjdi9xtH3SUcVrGR0LH//Rx6MS5Jq71Gxcd2k+b9OcFxMcp+6rFwD1low7LVF41GtzaEaMYCL+gaTivdx7wTB1OL6rRQDyTw0cuhoyw63twXSfuallcilfbEo3+nXC2xo592jLHAkoZIWzozcYpbtApdT9KDG+D9++uqWHoa+kxM1W3vHpUogL3Jls9KNHQkV8c5+Cr7Dq42AV3dcMKNPpm6L0Sw6TfJurSKMISIhGTt36CQoKv4SCKuLGd00625TtjQzMVti62xo+17uHeGnlafzSSn1/X40U90Z3m//KSC7O59nB1k1DERmR4wERP8ruk/cAJAvjWhAu0qFksTPbvzmWhyl5LQUe+Gcrcdj4M+bB47BZM4I6mjOINqp+z+MgkQCT/SEH1SKR5fCiCb2JfNl+Sujv4VIhRNOeOp2CkeNa+Aqb/W1b+8kILefutoQIchZ25a2iyHnzbbT1oJWUQPxWRct/lrM1VDtvWAbvdYyJdQq1TzRbN3Xhp+hCwQ2dDMlvvUTzx4Bl30esRmxdc7z5b9FYeJsLnFiTHc0Gw7qd5Vv2ZfU5dg8KyeKGUGWEmieEgs+1Y5G1A2eTrqxkYJYnaA8tQnIzMKWlI0Ff3AlE3umbzs3xUC2UsK25WJ8uwZSBacd7HPNaebxqN0cN+UwXRFKOE+ZEkcc0iVCeZXzydYnfyK1Vcs05g393brsy44ltc0tenVdXHkU5+N3ELhrETwuocWcIvXze9c8RMpAQ50Vee6pat51PEmuMDGQBh4qyDwbfWihuuwhm9OHrQ96PbuWUMIWnKzmFEAao2NdTsWVXo8R0467qhkycid5snKfHh1OB+X5WoJkjhRzr9oIGCDEl0h9cvbN1c5HSaKkpUTnkl48s5Gg1DTPH3RGv1zBlROd2Fcp5Ewi08tLbW/na+vCNrxbpLXqnx2YVsljR+nzI06PhjQr50aiGvyuB/K4XzYOsPmvhpDpSvJ1yW/RL0MRTdRadagCjHrDEvCI1ZP7pOSyKnjUlNo2QT2wxrpQ60dyxvSIaY8RZLbnu5OIPg+NT4f4NENTNmdU5Kr6jWwtPH3ot5Hp8tJPdFh21LnZ8JF65ou1IQFoLuSuDOP7YMjkf42Rag4+hSVP2ZjtdEZDx6BQpldXt74YZZ8savyAS6NRpxRpu3FK4MG58JDF09zu3QmE4146d88hGniz0/sycAcopbNAb1GcxpnQHsCoYP8zrFpIyXmLL32UYMSVNo1sjhaXwa+ASkfBTKE/pJGBTcfiz+EEfb3psNjar/3B2CKyDQyticZmm14eukSapNNrqBaOM/IFdByh0tpeQSVS+XWMtqozC2/CpkxLMP7p1UsrAUYBqbxOGO85U/J1EUbh5oXl4Yj58XFQIA8rW+3xmdkqkf1PkqYIibLhZ6l7NZuZZho2NIzVf9bpx9Xmpn0bFSuQdwCEqsAYwszCT1BduwiMhrikRjdV4Qu77iZnjmngLBVadf4GUqZrd29gI3aXMxbW+fLICcTWoWBVWLN4lad9d3Lu8hjKqVBa887/nc2Jk3sqxedgRpXIXTIp3khLrmF3Dp6S6fzg/n+Jjo4Sbkg1yabnAaCqvvaTT7rQmAMBwBJnHS7MRx3VuX9nSBLSKgUOEHiI4o30uoIknqxbE0SFNh/19JcQZh3P6EkYjCyQhd6bxuVVXKoigE7CdMgCp5RfRcDASBXQJM7RFCgNZh03/NJ9JzpZJPXIhY6bpmEsfh3bnbXWe8sN1WWBQU6XdDlUnUzvFG3nc8jvfbAa61HVrJYzlz7b0jnhXGbC5KW4NNDz6xEbjh/GMiP9+CB7eeWoy68GrT3ecja4Vu1ym/VzafXRBw5CigIb7a55yeEnaa7g6ccZe3Nvo98VI7tSfLKikHuRY0f7bVDOwWM/23anwSFJmziWC1ZaWHZVmum0b/eYFSkrUfYJJujBycSq1UEdia0BD5ZwZbJdjFefS3jCmutQ65tUgb3+uj40teEkZxrPiMqRMB1pHs5oqko8mRh8BSr2l2wXAEjlxaKGk3OZN41CV8XxGop9gJsOiqSObvyhi0tmvWk83hYQwvqmF04LQAWHa8pQMvDTbc4kOwF0Et6ZczTdCdvzlQ/tNSJkwZMSlzYbvUSFBEHjI2AoJxMIjNgnjueGGy5h6ja5lVHqMn6rw1OFYmpTsL/Q9IyUCpDVjPu1V4ZjSJOv6n8/T6G2MozynfhyPhw9PRQxNvVkTd566gKnox0oTUIpNDX4B4D4BmBbdf83uzLmXfaSrtT6kt6xRU7Tx8nIjrnMg/33YO4EWnQZm6mX2Oj2LmoOEqbdpKtVhUl3JdNRb+J1ZXO8xR/9576dCn4jaMrum/ufQjUiP7dU6g8yT6PEFSFyO4YPATxUMR8uxyEIMN1l0uXQAywUa625Ql3T/CjFjI5zZhbAt5DK6MK6qMlHA3wG+1ooaRoF/a+WEGJbeKczXr5bgX9r9C8WLcKT+QSa6tb1B6OUObzUSnPfTXZiUervxNOsweBAZiT7qgTCzpqkx+K8A+l/CSSUW3wjCdbaBnsW22G1hc8KmWGyMXTLtDtMjxjp3PFybSI5/8APqiigx7bJHLOmkKbqA2bEg1EE2Dsd3GG6Rsg5pxRp2VXz94vgUgkQ5UuP3Zs3v2mTuJpIG0qWYNeUuDHriQBunUL8n9h/LhPl3f6m+d/JegdlbA2skiBETMS6klRNrZoxtuiUXpg1xBfKklJvP8JkGOtVBHfeavZ9oQsdAniNUFXMc4WGIclffjNhCnlbFr8UyWJhJqK3B8rtQIPpmHkMId8150nSLFf56RF0A/e0nGH5ppkj9h4PNIXfVbMjgPkVWJlULFAh3moM87FPuS0LOqIR5VLBgZ0Ar9b5P5rOwiwAV/FhUhT4JpZUOdwBAIpMWRzX6krEzp5Er4r6id9Hzca9DQ6jJxR3T0WasD6EpyyOUCaDq5uecgDAmXKEjETIIRQNX05EpOoNl8KSBAuUW4rg5X2LkQBsT43PlBeNGA7f9befyBq0n3RmWEI2mlbH0J4YQRVlk4hUVvwWo+op2ewSfYZ2w+Yl8KBZbewSP/zkJXFJGuYt1ib33R4zZPQUKxt7yyUcT0UUD21rBqb8vFL3XaCsg8qS35mOXEpnq4ZvNQJ/btkHb5NHsiMQhG+Ww06SfFOHdZNPknUs30U1q01VGxp4AzEIXunSJRaLdpmJalhFhQZ1SXP0uZeJY0bcFGdU8/J8syDgPCRMepvP2kRZMeC6XkrFsUSboyWei2ue4lizIjdxhtYWMhbqWkp/nsj0j2wtUGy1ZR105YxNo06exd/NGon2lZNE5HIUivGPF//QEJcEoRwiWkUSL9PlDztzcZt6AeECLFZncZ8TC1Y3ud2Vn8D64z4fy21+kW7O49C9gscpuzv5N/ZTMBZ4unBgA2opUz5QLqLHu7XkGlC8EDcJQ9yBPZR0btrE4GE/KxKbtnmnpmkwmKn+kcS8rBJa5miJpGe6exFH7b74Ft9csvhdffUTt5bfwt18/st8u1jvY9Kqp8kRzYc31mW5aoQmt6HYYJ+Ejgq7t6tKszcSjTuWEvL/Fl7e5btEKdb7R6QX3wjR/Z84UjhUMcvt+D312H5lXr54yBrycxBiKs9SMPfhF02F7QeQ7naApreNz9oGSfe+K7QW5YK3n/1FLp7W/MuFCzMqQWYWTDLSYTTlrCc1cx5uU3NJ1VOGZIQWeIZjrEq4tvFCrCtYwL6sv1OK+n6ju9j/5P0Kmnk6bJE1QoH89H9Zu3Y4LbPSlo3NK1Ib5aZ2JJRKUuIdvezPHExsNdF3Dtb1HUEy5kD0frR3xHBhk4J6VrZFjJmCJq2JsU9uIMFAXeOl8J0B9Wpnb4/L8NU4cuD110MZHzTNP5ic0zhTx6H0WQM6GpfXS4vLbOVjrb8Ix/NH+Uaxg7r99WjFIho9oqmDUX31Jfhg3X7MOnDPRowes76gy28XtCsqCNgJawBZUdtpPlXBn3soL5JDiRH6uPQ2N8y8mcdTnY6OAvL9tw6rLkcnH9przzh7jDYdPU6GA39qoN9+tmAOfA+bT4aw4IAMF/qXTXH4TtRGMj36q+ETxm/PAgDG+MHbZmzQv0gw/L99LqABXM2KapsDNElc8vP7QQTQFHR+I35yKBD5mZkR8NTJAZ56JIS4r9Sii811AkeOnf94wpDHIhFqz0UdiLheMhUHT7gUWZvZ18SE1dLfJB/AXb4UDeonethjfIPv+GtzHdGZHJPHavleJxekO07Ws3NBT7Ek2KhtxEuTLoGVfzH/ae7XVUXXMIXuNaRx7Vh248XTJxLa46O6GTviDS3NJRiELi/aNBHZIGYHUMFczr6mBST0yvnnGzEAzNsjHQFBGW4x2uIfOofHl3bl6tmyVemT9HSWM85b7rNDfzNBS7JfrbuStRQYAPCLr3pn/wCWWUBnfvT5PkQuyxegk2Q4/lVlX59BfpgJNyvWUrPkkx/Oo2XUyNIaHXqf3mCY2l8LLXJraF0AUodwM7I1qhLpF9m+HI7meZy5nU85rRvHTDRVAXkEoLwcZmzgY1bIoaLwBzgrCmpZORUXdjsc10qd0TYJIjmQXYPU/cGjFaByTnpxbT1YUE2XcR4KUqTZES7GuT2P03vFrweO7ogAkeqpnqeN6po51oaxpgGcBr1dVnzByklHJq9WL+gyevc9Z1GA/0H6mB+5FYj10wB/2QIIPZvxNy545SiVN6TqY6mwEj66fyQjs8V78RmWsH8YMADHasDK3fdPLrng1ufdgA0iHPfHJf0Cb6RjD2ctWciKa9TqE+wR7VQyhMn9/XQqRFRloXZTlc9CxVN101r2s6e9l/bH/IB+6onlSF4FpFVrhENeazXvdFKwkbU+BVaI3P0wuRFQ6Yw5qULrqmO/2htDenfSlCvYgMUF/G6LlBJR5aFQoqd/bBcdFpI+myj9e2G6TSVlhae6MMB2+UuKknkaHk0VlQ3KCUDohHAzJUBSd878c1wugW9/gphAdptvKS+nGNa7Ufvo5Eb8Es6IQfpYxSPH7W/3NQEbgS2fa1F0oWgcdVevz+hpyTap5EDM1Q5WccTTYOF301kj46Tuy1XY6CJ67aPkQUrtY8eD1W0E1I9RBnI6wYCz678YIdncgXa2tUpU2UWTTh3OsXxCc4ce3EilJzoXA10rENVAwwaoa/Zqzmz1J9j5SxKOVxbRG7PzHCi9WuXsbaf//Mg8Z69D7XFYnqfxJpzSNztJUlg0SWXZYzo4F1bzN5oCfg3aaIN545oFU/I7Fw9ZsgolHMsdRK2HgSkdZZrH7ILbckq4hzfreTNhLKDoVutjMhM1ZJAOhmbUwb89lKcidiSEBlR9LvJeLF5YaoBE8s7TU1j3Lj1ZWVKdyvoBCp4YbyrZw7ZllhbKEMhErx0MCYNNh1QHnho1LnLGJURePOAVDSCdmS45reubWpTzqHtX/alH6B0mKzeLOllTXID/zU1u08UsEIb6L+JApHjmjffHf/XaeaIqIHOb5a4KFQ9HsCr5TrQ7ioK9A9QBjhlGRU7GbJD9a3jo+J8TDZFNPApVbBMUHVrvqcKH3+STlIzASBHC8GII28VYYY54NLEVUPa18GlXsZbOzFau5BJzo1MX6+J/ZbfMTPmLKAWAoIdC85UF6oKc1A+dyxJUh7HF0dAEkg0Mg3pNrXxiQ6iMDrIujiGJFao8wFztqGIDqDYMcB4ZWn70dq14qRoZZKBQzRanoTnX2m+K7sqMNkYjUjTob8DHS5ZGWUPiM3mHRC7j9lWR4/9SoqEzFAO5jnoeGhxstg2M3OFqmnpdlBE33YzUVPyCNT/BQBGjYqEmQ6fQV5M3Bqs77bwBpEqq9Vy4/LuAt7DcHDpezx5m2ceLmaXO7iiO5kUnVBLHxkN7GrYiNSZx/WxQM0B/+tU1wwZ6bFNI2KctSTVbHTQAs99d1lDWWXpqLrCjX7HgHSgxWcG6OXlZNniCvil60TGq28cQwEUBsUK1wOtgzdZBFn2HO+Zv3MlFTBSfxTDocVpZT853YkIO+lZR4M9+BNQY4ozkbl70vZasAfvOGbFrjclA5vbK5xrZPPRUfvQQEmLiKqqWsId0boGGpjen+1iTjkTDP9E9U1favCnsqdBzgMQXMu6XMKfg2trg7c47IJFbGRL3MXB8c56OohxrM8LySLVq8jia96sIvkzJyczJy4rzQHDUbeyA4nXALUmkWeZwkpqjppkRqsRRUmAPIu9ISuMQy0CZdwpDzEkoAgtzaLra603fJSP9PQ8gedlkCZBeByvwe9Sl3IPxxxZXWkJTTMsgz34w7bLOoBhjeHGcxej7Zmr8pIwchCE+8fDPhorW2DDYkDRCSfeSxHav1g0tH8Y47uK2nwhza32NH/s0WS00yh14ecSwOErSKA+76y5R0RghmpuuhyrYze9616Het+qPuTXcO4yv+U4t5znxNjaR4eCV0nFUAO/u6VqY4Pmy1mXgweCtqmvk44CNt73MVThwjW7cCMYLzDfnN3M6MOxJ9WHsoqQbJfWu2ojGQ1ZBJNQ2YU2HuYwJ5Y4n8DJ+S3a7ID1l+SQ8jCqDIufQkS+DJcW/fhhFnUqlBlzpHiwTNuH2/I3fyZ1oVR+c47pSvKy1ChCd4IsP7NZw28EVg8PGprAVbQfZcuCRA/9LwzSpb837kbtIRLYqfRuWGYvqc6jVVD+/CXiqs8iX8OWyXfK1ytmvGT0ECCPnHmx9r7pNnDWW8D4D+11/p7hrx1amwm8yGyrg23lx4QutiLYgZmLotLKwkr1dilW3N9C1tFEFhI9jeJxc3Jh+L6l416P7HW57oxqJCmSOW0wUXObHnKru0+OjrkBxYcnPZP2auziS8+ZFt5zHBZt8EQIAL1JKRj3AUygz47X4L6Rq7GHGYtXQxntjOd6lFXw8m6NMIlxaw6sUADu6PgwedxHIja+380mkicuP7u/tH5tE2++0krV4OrN9agv92RHOJM7uUGqtlJesjasz89dbGI2mmTv+7zq2CQhA5PhF7uQmIZkxnuji0jP8pCam3xjvcmQceNqX3/TgIHhgnxsZ+ffW5np9STgTiic+/Nbr1293j6u/tW0tn4RUxOr9xxqf3d+2aHia+yEf0In/kSQCwxwuiKeWVRfZ8NEWZBNWzWV3jbkqZVb/FtvAHXkkWBUYyeDlEaJ0nzIb0AZ9ChPSid4dbSeGzbi+QrdoC7Yag9EAwI+54222efLYWSnBEFIPyk78bk0mQhARGREXPgcRU8Q57JihA5HHAu7sxaKdrKRs+59obuwG9OEZ1LELWhg5d4UNZOmbsY6abP4d3kSzgngHkzxr6lRb5Ob+YciUHN7YcdjXdV/0WZfwqwbe+gl/blQEnQw45n7ECzhhfDQhs6GX50ZwcgDyx+P1yIlJ1qkxrdthfkMh8LPf7cwPnSABWAcEQqsNI1WPr2br3AZvOYJV2dWPwdElNbdsQcYEZXsheAqKOIFXlAd/qRFhjwQfT3w1yhy5M2yZqVtiaxjwJZIeqHi7DlfyijJk1s8wXJT4pVtTkEU2T3Qxidzge9BPA3JnaK2TCVWeQzHWklXk5mQO3OmJduue3KrXmK7RiMcSP27XIhScZQBneKsqUi2EbCV9NmavJxd9gcd8j58ehhb4Lz/Mt22pEQn3nrpRfl1ODAWQQiKK9eTYXuMEOKt7P8MnRxohWUhjAiWyT982CwZaHubbArkAXrgFHL3/5Q71eK+rmSHZmoOtbXI4/LuEVAh3ve1YhyQbDYc0MhUZk432ulsBvFU54dSDQH8xsHz7bATspXul0k7/9e5yqHOI38re2wlmpQCwW9jpJhXJTWzj0Nt4EOplYgi7w4HJcr7ao2yReCMQ2yTGkxkiZdDH0IiUgTWgdhB/uyDkfhemdoP+3nnMyIO5HGZ1y+AMyrv+Jx2tGOZuSxLar4YgQSKC4OOGFl9x2hUUudPuYp5VuzEafi5SIltLTQqDCD16hQLIRYt85SwGjAG/fFyTJ7NqAa9Cix71aNkcnPyo1lTBQcYUfeLYQGhh+wyBHVeq7r12ExjkZ3nisk1zrFuXHZYZp6o3CfsTplG7tGvkKasKU1jLD4lKAI4XBTR2avAoGB8Jy6dHu93HqXZf9caBpKUOb6V1XYt4xtyUTefl5fDMeyJr/FG31KkjHwMqsqIEpGRtWDiq7FiheHpU777Y6awDHJsJt6s3zBlAAyQkwKbghIO/c0yUB0YDcbL/q/nuSVsbzmVFn9ABaBnmwSj1/79ok2q6nWmemPQcw36dtoU/daGTpWVDB5QK1k2dS1gTUgBln4BK2GlQHbAxdMMQhUAzsRNnlN7Hkztyu/kJA4j0CmvcK6VQ3oYAT9tuXEMQx0eTyeUVIr+WZ2ptO1qQJR0qLe58oCQX9/T/0431KS2HXVvhTuhUdkUekvInrRU2XULSQMLI+0iOVpVBp0UFh5ZjE8wAgAXHBQRDcfSY8vMn4O0aEG9XCX+GYXS9tHhIslJ7zIGh7JmfjekSTwq6HeKkaLsetaTxZo7Yr8I0G7qg9uPtfMPjmNZaKPukqIu01HDWHcvb8CaNrjFbncAJPz03HL3VFMI8Yv/bghPOQ5UTgDI0rPN8POZQGlLr1ud1xv4Ssqe9JmYKGnuhprEnDV2/baLelUEgFHWnHuF9nkTkuM7iL24ChofXDZhf6pQ7V2niBDrYdfdUcHswkHfPr45kw86FZW2eoLixxQzMyGpWBln5yCOof/VFxBuUhJ87JXbdO6YyJOvK5A4qqZb4vBuFXJkC+FQN9X6B6zTz7fDEUqdHB+JV8i6Hg4422nXIWOMCBw07th1ZfsOF41upF9tCs3RMXJm025CPEQf9BnEMmIVSfvh42ODMC9QV1t6OFbPhcGzdML3kiN+TDibj2x6DE6C6EqfuN/nmO8XaGbCi9IP9YRdPT4AOBiRGcSyqb7XkBsrLRAfTpt4VLOg+Qwa0gmpbJ41AIYjtr2HzYqQepqPXgjn0R3/teDXtLeeaVeeBKydyX85gJ0HL2ChXWfkGTzvIAYVsTwrKYxb/msdqW2BzcHI+AnDt3CMEcurrXulJNTs+x/Bo6y4iGRPngvEjq61ToMLK55BCqSQei86ytWXvBST0AoMjjxqGAFQ3Akuh42GcmD6NciS6DXMB7zEhxfsy68QJxPF52bV0MLxsfdHAkfB/R7l600p0Gr/7DUeIZlbp5nNmkIBXmoA8mJmH5WXk6UtfodIJbqGn1xWgyHqoSxN+uoMHPJsEEF1gjjZvw8WA6jjHUnkqjk4KhrYJlnSDY7QELPnPiGSPsNa0cr0iU0SdAEgAfRTpMRIASxRlTiOkdsj96N6t5CuFM92LkBidZctwyEo75J2qAx3YfiYiyTieZKu5ZoHWeqIEXvFNXCeQk1gtllH4jHOcVZ3C8XsrmOSlOdIuvYJezU+NF+o/hGDl/Ro60KS8mjJ4Eth3aPVHRt+6Xt9L+wbilrus5tUn7xKaY5y5seHnFLLYvM9eyYBrCavEGRR0AuW5+r79DCI/vYAM03l8iBuSVPRABtc5aUQphnW8FnfIhTOEVL+nssyLO4uNqzQPESp9rjAgH553QxmJh68yg4iXSlQZpwj1WXbto+kEfB06lRaVs3qa6Qc9xViO/DIb7my5ADWVyNKpgCjE6kLXftRy8ZepvyD9bF2BIvjLEBoiHGMj07j131oS/9MuBmDdGOaT14y7ouLmME0qPdzdUbZ56ZMQ/eEo+xrIC1vvD5qe+SiqasnBDYN8dobFW5d4OOWpjPKBV7QgXfqu+UicMMed8jFCGXOKCXCdsimBP8nI3WO0vOu6nVptPWoj9k/1p+BiOcsqqEJsNNjBgvArKCjHpedpen3xB2NHv5/INUyCevalFQR20Q9wrHQre4UyPUYmV2A8qQnyydDzSgA1n4joATXmrORCrOZq+K8YHSeHYCKxpTdRSBZ/6cHyfFETqRKXq4+lX3uCB8zOmpYJDF4JuKG9F9J4QawAtK+xWfQeT8kLRGXB4hY2sEVepjLomcEkGcc87aZsGGU4JxUFadcr/PjYg4WRfH8vQ1p7tusv2w6kCGi9D3VHMitUKvlcY6EqjBcAh354MtQyMZ3N6d48lNpk2vU8KVbO35yu2esFuC9nZ2NQssYphrodnHvTArYJRmUqYSq5+vDqw9nK09h9xEPkLm5K0Qg/0Q4c6AdaVz5MHSlkz4Y0v96mJF5g6NkT7Nx1moVGl0XFc5HQ2lh8KgALd8xOrlW9I07p9my4wnCkYnzOB6Bl6n0JFmO2XqXKqv/D+P7TzRePAq6slY4sQiTB+5hwabGuYi/0ynf7Etg/Xsvn8T3AT+hvtuhbIw6D0UyJlcd05QkpiDAz88vKT/6l3zgrocS9fAr6EdW9Jicp2Y0lhbIjppi8leXjWguJshKCRIxrxK0my+TstY48kWppnMOc05U7Z5MRjF6zKTB2FnmmzhcMxX767smuxQS7jakdfq7avkbcbKEp0O4z8mjc3mkxrn3uZHyiorrRflwmZAkYdhRLthEaDUBkzvYVmYH6LYoffg36FvdWjOMaBIU9F89gVwrnS2uCllKUVhWhkjs+nJVAS+xfV0Q52YH+5J3y6IUbQMRvzW9Qqj9zO0mA2UrQgV40P/Rqwu0Z6ftAavWu2dUwm3cqQY+SH1DoxCFoTzfjJBs6uzpSnU9uCzwDenNT3h8NRlfHH1K1DxAQ6Vjbd2DeH7mlXo1gwJgzsY//Xl0rceF1JfCHzuM9Qr8xldWXap4yCjBbrY/PFzOxq/fzwnG5x3lJb8rASLxvFdjmNUhkkVT62bVTgaT3k3fUSYa9fKWb5WlKm/0AI7MW43EMjNRVHLvzJzuOL+/gtENpReXz7hliOJ+gdI2w8m6RGLK5JCiQEWqW3OVc56r34LvJ8Rw4fN61fdy66rspnhaKmleZEILheKqFhJozfnTRstFYyqAAhPi2fo5qB0BDfD8dEpTuZJ/n1H0xzfWick/45ykWM9K5IoxXxel59ArN80OokNZ3oNEIzMdenBPKGfuUZzmGQBEySibuxFATEIa01qZxQTBHIjRt6d1B5IJr3L+QYX+0ADvwdd8882PIFBPpgVI5jre05bs3LOGmThzDdXKZVGOTVUe+1C0fkaXVevYarrmKlDUQaffOnXeuvd7RvcC9FJXo9/J6rryu1BUpa1t6iYNbaDb3hIRA2LKeFdDe/2heyrpFJ2TBXkwyD1rmFupIBmn26zTD0kv6B94FhuZTpLBYdKskIqnQlnwLKIvwu8v/A4Xsp/NjYE12L8WT8G66bXIBHFlJEqZXX8BvI1VMcUTwY0ejFi1UjxuFjx2hLaE1OGByjNeRFkjk162aDdm0nrg7c5KmXVSifQMU6pUU5ojvRkwQZc/S/Safh26ZTJWAGiys6bxMXWtw6TvlAuwoS6CyaD0nPyou8kXjeBNBGMB89eCY9eCKGCVIon1fkcuwGB1Q964OQnA/cvSXNj7fOnUp8Gmrl3mO/bO1YOjZ4IuT5rK0/yVZh83DJhaQCy5L4Xts7BD14C2U2Z9tuGoF6oh/kGRSjnWDZKPagzZdPvrlqNHxrJ8Mj65Ky1csNQPpbTugFnk7SWlyg90HaOWRYUPVCm5vhRtPPrzT0iR+xcPfsYgbivhD00S5XeRiI2aTpN0v5yK6G0JHe9HTGArzzlZNTRlEIFa/kxWCTq7BsWLWyLoL8X6VwpZy6Kt0YiT0RgQd/D+SHNSOX987MPkFvLz7KZnptPMimN6AFF6wLzWM0sTTS+USr3sAYA2WCdGwizopbfL04GG2boj6dA5o8dcs0oYmdrmfJcaDS6QTgDQ/IEftVI0wUmLp/cQGGhd4+QUYuZoIto+iTggjJ9Xvw/EPtheGc8cLyP7LH424ri1NE5Mlw9JqaRyEZdGet8fK1i0Flg4zjedGtl9uT4pj149c/ViDodEzvvN0v0SdJL7rkOd4U/BtLNelGYg2mid3qEeku0xAQ//XzF7Nvq8Kc/ApUgegHYNqrdVN4oDw89Kxee0V3CJLl7rb8BBA5oUwu6WF5rsVqK4ECJp92zZMmoO+325fRiI4LdNARO53ICMYFIDoU1qvDxQX+CPkacxkKmGnas/1gP/dJqiTNLbBXjklBTlfiRXorRg5tzesh4CnNEQPMxGoTE8XTHXVuyMpuPPDUB1yLiSU6bEK2KlIANXoKXPCCMqK9XctYXqAXQUItjLN8Qe1KosTcMg2HcXZAvBsHstwdUCC70QsLlEiOWDbaWzF8j2u2BD4EnaIR5DPWnTj7XtK1vTe7lYRL5KcYrH5sfXGZ4j5ZwlUnLr0XUfrnFw0S+C21MFqJotPqgh5FiY+CzcDODDAZJh0Mo0aasBfQNBompuECyrshKi7GjOwZaEwx/D1qe4s7NkNKM75LlEYe5wR1JWm9vf8PdVyMeWIfAUh6DugFVb35a3GXhc31O75BY8xdmV1DaGQNQ4JH1exOW1ntYUBXLljlByKjPXT/g8lFipZbe+GjB2tu4HRCtHMp2yXVy/guPB1YvOzA32j7QWzR7J+NanNv0k879JewQagmOvZXPTu0UK9pZ/+9awaOBS0FZddzCBDMM/2Dk6LnuDyWqneSkzAgY4VlZmvrFso+U6KIPLMqMpk0SsTvJRmNaBaUgNcN4mTK+YF+A5N+mtpf2iVYUCUgLkvt3raVrZlEfzpJx4FKlaNiwk++W07qWxyNZuVyJPYRLHZlPkMfIE0ayxjcRqHHnLJckaxAeL502yX20dowkqg2EYZYhA7dub0EnqYLiJRXKgU0OQNEmCl0bOGPAqDIsDNBBo15zIhMywY/785WGrfcpwTaB8jR7iXPCnTZqbAo5MLETzXcJ6CbDcFlzfUDBwIeM6SsZQAAYidhXTPE3JbZ9uo7kfIxkBnSgsh7w0eGL/aGz0VaW/1irwZBRywFErCJu7Vqvfkn9lLYnZVp8PR5yV4HQW9f8/Tgbrx05EkeMq8BOHlTdzd3qWQF1n+30z7Cd/iKctkOKg9eoGNGue9Sb5xpeBU/H/dobKm0yR4lXAItmdVz0EgCqOfzEkYMAv8ukZtO4rayQhuNP9+2QTyNsIs1ftvjMu0pz3aAOOdtbRO7x3b5NpQUXdSuZ5relzXajXBZP3OnFxY+piNvwD/TD3UhxVnrQM/fp68eUFpTpimtpfJCWK/9HDK1u/UHS+K+ZqxMuPEKJaRfosMN8VqGU61i/mrHj2dNZLChMvQny7EorNSNRSs9E/eo+LzrNlgfEs/7qHhec7rtXwO3H3EgPcRhcus5EklNN+Qt8OXptftS8oRfTLWiuhU2SJSjkpPlRPqb9+gn2yis2tznUOH6EkKN+53pli2po827BdGSj/OoeqLnml8QU7cr0bLWixD+2LP/NKv6Qq9Wih8DC5Xxy7mCN5RDuaiVPGETORrofbhZZUqdi5rHv9zrLgiFEV9UVonQiq2/x79+Wjgn7CvQ2LtZJ9FI0vIPd9br1TOh2D3ekF4/ewYl/JAAK0Kb6LXgp54zS7mo15ufSEVqk76SP+byPm5s95n6UQop8aGTwi2+ss9wApUgxuqaHmFSV7Ad1GB+OzcQ7UBCZQMmq6/2+IAIjtiDfv4sviBAWKL6uBk21Lx7/siVN7VTiNbTjh/+U/d8lMxdpyhYvD7pcxNxdle7vAljDHr1MHyWo5vPiTot0Fi6PzqmBkqrmZKbH53Ih4sLG+WCCH1XMEnWeHfTh0Hjah7OSm38uObrPLBvVlDVpFUlqkkYkXeg5ktEf3n7bPjwzpy1vZlpIGXTAza0oBTtBbySj7UkJoQheSYdOteK3EHF5lH4OJVI+CwjlVfRY1mDebbXLjKO2OlUu3sBBGoOwBxu0qG0Ji8EZqD7X9QnCZ+WWPb9RSTTYUfvflVtOlT+0FpEgkZLJei07rTJSSmIZsKVuC8xPA7vadz/+u0Q97zTWbFsKSck/NaAQPEmvI9dX/y1kYbBKJ3MtKVA1LdG3k7kTbmWfKfvAl+wM1U45BTbYA9SxBmFB8Fz/HUhto94e5L1PtoKB/8d3WXxLZH+sFmR+VYywTvAK2ev9Si4hkJEYgmCH9j7ESJsz+nxxRRouDLMFSknArRd6eSeaqncHMUgvhD42EMtmIwQqhIjgS+uHxrDwpApFuZz+KBPJi+U1c4o4nm4hA+pZVkGgu1dPo0n/ksdMlTuEEp+usl5svJakBCxbDdDf+vMjOkrO3Z3M55zxdVX4uaKFAfK/IJF+4awyTZBPs0/na1xMjyJP/Hs88dsnaBQUDvwoYbd15HG4msKbfQfdhFwvQnTZNvMml9ZDiyIwbaxlOtaYJBg19fhDhFT6O95GlYeFX0CYWnaRcltmlp+bPsNfcU96UX47l/Ow9iJ5F3Sm/B79t2l8GGmANoT4L+mLjjENAbC5/vbYttdBuPyOe1mloa4EYU3zcu22+MM+tTu9FECShElAYSW56HNjjm9OtIj2XLDjpr8GViXljRiie6HatoORkPEFxaOj7xPesge2PhftTqqcGLRwwxk+nxJPlTnhiu/arGVOCFilAJC0GiSLWi1/25QLqS/WJdfz4Xc6i0NV6MdILJ1i4eem0hpV1vv4X8fjRcW+Cb0M74ekqHgJhdse6Z6Ag1rNIAhrV7VPjS3HcBF48OnHbOeBH1QrQsB7Tlzz3aqruYbmiECGrY4KY2j/IezY2lxLUOKLrKYWuQJp6eDwHvhck+4oJ5JAvpJD2pHgjr+F1w0tzdNYPRtWrHymj1U+qSVKSknlqofsnNK3glJaWHpSsKOag5gmU0ZVqyKg23EyC0FaibSQjAbZm3WWwbDXtbTyfr47O/m+/0wR3q1JOOCLghrUpjni1GVTOfrfSJxEWRkb9Ha6U5GBme9yFuJrKXx2KHKNPOnS/WTDd/EyuYf1mvJowdHVJVJjo15yI846MDDkdnbVVQdo2Fx8BUhunDys0vpLTAEvnadGaJ8xzxkdStzrEgJkR8jgzJCXJcAaNZ468tO0C/K9uIZNDS1cWsE/x36kgmnWtskMnjXwEaLdx/HTRESQ9qoZkKbuzHiX7e5GQ8+N8SbRuZblAi/mhny4n5zA8X7jWu/olN72QMBFQ4uzyPjaWUSK/l4srDqrTpZCY200a7R0RqCvuuezVy9vZiXkLLRpPY7mIcwB07GdWvAgUfTrL3TnUUxyrbGtOHg7nvtX0wepedLx8o4tj4ZAADbej5MfDKPWbfXRQbqlFMRd8hZgQIO8pp75urQgRyPc0/zaDd+QQGXnDmffN/yxwt6lwgW8lNNUEYkN4FRVdDkmkiV4JK1aZ4mEjSn5LryLcEw+9hOC1fjxYy45cWHU/HGoQjqWGhJ17er/gRviFhsoP3yitPB2OrnV6cuF+pbbwS6J0qlM4S8Q5d0Vtpl49QqCOMKlT6EszPmyLYQFwXpLrnBW3cexNjOJCHklJGTYbTspwC4j7S1XYQPFb3fIGhlFUrvtwKV/Xc5uWAllHZ3vdxzEi1rdx2sZ2fVrMhWZoXyllnGKETCD0L2KlVEy3Os61/VqFR4gHrwhem1il7NgJktushJsq/CSO0e49xdPsqN0jwhhkYBSXZDxrsEbdnJQu9VFxg6coh1RX1d6RC4deSi1RPtzqUQzFu3Siii6lAK6KNYOQXPH/Tbx3mDTFqiwUwXMXW22/Pt4ABLScRqY9uuushjdxz+bRlYNoLbJFwwD4d+S7e+NoH5p6WvA3kU1Z6q4dj0vR5Hpx1eBxrSNzgAWWvNN4PBmHV3XiCb4rx1NA5RanrDKqD1jSb4pI2Kif0sdvVJy4NtlJiRrqnLS2z6xpnUq3h/hBe4x/HO525ltM5VdGgicLeJASiQFLYVf4L1506kqdsWd1l3E97qKZobECRrkQg0buxMYldwkrQTn2d4WVgOQUAlh/i/f6efHQjxDt5G0hYWAfnromvgVNMUbtWNso6F59uStYtBqCmRzOBuDA/TIiqPU/g0ppZLikGd3euC40k1PYT7SiS90BxGtW6K9v6Abv/1F4fzhOXk1kBc8t1Wfk+lZJct0/jINl6E8aoS087z7Wu//beBGJEB/XWDNoy6L1kLWUyFdWog4pPPjB4TT4kvKBmp7PnskIhOdT56MhHJfgTpQyDN8Yg0KlVOGNpq/vIfNJ3eVnBoXy1QNwYnU92TpaM4451+hP8HQpYTA672GijsYO8c2OBmnxDXBF+borecDA9sSB0fzQ61m7FCwrTuPrVYq0ejzQmHDoUlNkds36ZEp0K+Jgp++Z6XRmmjP16nPU5ItRZcAoFiMpi4oC03/87ryHcR+A/duxRnhA3FfwIJtuKJfOZNtinCA3dH8UqeinXlp3ZdcDPWqzgCrdeKHbkU+VEqluyHhxPRbETNsKKCPBEMNtlErK6TEg6wFp3eSvSyjqV/eW6dBkSjMgrbcJEhtkQoYKK8njO7+utu9E4zZjB+pXYfnchs7IycxW0pVFKjm47ZxV1wKaRuyX0KTEStGqTBmUHpI9gTTTz/lXPxILTfx8+uemX/kQoanyEBX66TrhCMPQhMt25mktxKsosF7XuitBRGT0lVlk5o1mfa8+pRr7rSNicdsOABm7NQMDg0Or52kMgOcjYng43Z9kU9vv91nAHpLEpboYjQWSScQJwRJKCd1d2JPhC7igP5LTqBX8RyrT/WeSTP2/tcUAEkiLogTzg1n8HIt1XKh1ftLBniXxQ3PAlVXG7CFwutmawif3yZo/Na1+wuwIiqJASc7sQKzTuo7wTBK4gnvMookl08zbVD+rJf7dC0blXcfscYmOKjG7aAhyWMXQh5K/Cz5T8CH/f0wH9Iqqqx9R6n2Gy7/QcKtuODMAl/+P/itPUdTKOOaR8h/gHlGWJ81Q937TjMFCd2bBHpc2wHaRgF7MwlzF7CeFl+SFCULCtH5wH0SM+fOVqcl+7IlckkXNBo3bPRpTGm5GjqqBxnc4S5EyEpaG1RJKmZHahELT80KSmEfW5S3V/m7Q1kT+3+MAeBrhLivom1cVAy0pnAQLcEFGpQFWDapDyjEpNZKhodDabylNca2HpTk8+AIoegykYhnLkaP/8JGhkZQQdmqW7/jIAlSRHzMh5X/Km2TcKSv4R+uuRMQS870aI1/11WLszuWRBuz8Mxc3o9YJTQ13urkNH0+4abQ1W61rYW01x1TsEHPoBL80f4iflgT0Fkff51LKBXw5r+XzDM2+whner55QxTMAWPsUYMhw5TrPsONDmSu0VIuArUhLJ0dH/4umzk52h4gScba1tZYZ8bavJUBUrA6+hidqurVfDxIlkIX7RVtLHuUcLGAkGqnX+hyTPCZWveizYlMIRX7MpjRC5sPICJdgsf6YA3fHjPm3jNUsnG0b9DLPDG7QjTTLeH+NpMOuGIjEFwLOOROHpToWPHB18XjbeLUmC3X2wG6Q+ROpskl0I97VcZgFZkrzmekk0LYCRgyCt2NI6oRmOK0mSSO16cBk9Aeb8hMZ3OLOHW46ph/034c/a6dgyM3DwdU4iJwizS9Jr7IGzkRX4xKuxE0aok1sF59kzhECyW3G/nD91f/JffKfxpxJpjlgMDAQVMf2dAx7IEpxy7V1PSKHHmME+gbbEZmPrMFE4U9KyGuA5LZKGPMD29vIa1O1bEoEX8dAZthl2IomfirbJfXmaFW09HaTOdh1nq2BesUhMh53jFWBIMnzm5iny3Kxw+B1DE388c2TDso2G1G18XKuU56YAbzLFeY3HhpLzbM/+I3AmVGR2+fpLvb7LVxEM60seMQiQqE5iSQXuGvFrGtHUJ2Sk2f1ffSOHWyfGvsZFqNgClfyrfH7jTPZHVY2K8oEXiCNBcELbWK9htwsZWzbXjwYgrMRFbe76ESG6quQndxn/yuip/Gvs33FkhSgUeTo8oX6movZCqFsbtb3QFoZPJZxgvr9b5nkEtkr0kT7H/v2MsEPgJy+R97KY1PCAEviLPGHW6UoexZLFfSWvZFsfSRARUlD0A6yG7wDKEEGZAowSTs+ydXtW1z3XB4DSoTgdxLRwLyvvF1xvsPI4KE/w2cZNslr8HZv4PZy/CbWt1HQ4njB+e3vBczEUARjBIv0Ay/TEu11lht/brEdnGFdU0e+W64NOB1P+3CE26CzMbE2AufroGtvVTncg4i7jNeAgu1c/8sH4q2GNutPgkZJXrfXE5IZw/MNA7x4HYCrMPvhW98JOFKAbeSraJd4AsTxwtAourUTF6hGv9jj7Y2CXNdo7qNodPZRE6tRiAGrRa7cWHunRZeI9Pmt1DxjRrZJAiNOJaI469pzOJ1rzkdqnRfk1E5kg0/mCFyr/TXKDKk/YvD1FK1ZZwVqBEQM0RJNwfSOfu/bJCxFBmVTSWSTwEmEho4BBIm7LyQR+7bWrfvQ8AUFVW8vq2dQYWGwRCb3DcNUqJq5dgruigEw9QIdGydSYSIRlozfNh+n4mYS3NsCrolmFoJHgwOpMXiiEtTHJnmZDP5h0IsZPOUkhAeAgTqqt78hDD7JHcVdPj6XnwZ+P7hHHRIdSGNQRKe6DhiBLNqQIwPVdECJF6ux+xUgpqHTK7ahkRCQvHBWd8EwEMwqSCmLAr/rCBOdldGhqFdJ4nOw2Q8t89iz/wm2xqHJijTtj0X4nEcfRAiEQIE0+YJhFt9vtMEYTsC4619uA+E0GQPNWG6uISufTUetC/h4csDJMnl6WxcdyoQ2dgO+4pwVKkjVSbEz/ZpEH7/Kq2wDZTLsqCbrbz9XESB9+kgGznET6gdLVMs5Q4X0cpTDPVHUKigeaRtlYnSS8QGz84y954ycPHkTDYBaLkggBHaznvYFE1/506O7kYfPw3Jo/dvhzIFmAaPIdQFL4/RXQrmsg7Tsdx4A7341NJ3KUFhTrFvfSlRrMXotIrxeVRapmQQ1Hs/MUYqlwE8DaKG0Va8dG7q/SQnXWWe4VHm4aR+J4lOIS2QjTqUhJy3yQtWqKQgdj33T2sqWGWBpcrU4lOatMkliQpBUPuvRDQ2cIBi5fnl/qi8UeHqKG6DbEh4UJxxTWkPA1jNuUuMMeyjPwjNFS19eCj3S2FtZ5O7t0y6DotU5KBlCezI+OoWJQNaDl/+daLzr9cxS+sQmPHZZesozWSATlMcyv6AMlX53rdIExuNFSM3qfbAUS9bxkkT7aNk+LqhfCbGs4Kjku48bgdOPyLhpk6WJ3pTBAXSAWem5Vc9XaHd0wgRUlIv5turCov5RVGIrgvtIHSj0wCbXq/UzekKY+ymBT4TVTBJsPaGoMaI8n5qYur1WjNXDHGRHLI3zObuEleSiynsmUl0Wbcds15rOctZ//zdewup8sBHrXv8eLOr7m6mHWfpVnjUZUVgHo9snaSiXDfzr9gLR77VdZygcJDxDmCZiXEnVQAamacYvwxE/M8Gs/95mIH91cPgyRNeBvY35Fp9NRPmwAuBDZin2eaSmZXsmI0B7Gq33reEeFt+8GjEL2PG07+hrY+jgkXt2ugq2SfWLUiSXz5FB5KuSZH4mDcxi4nnBYnw8Ms1huVB6dbSg2MggDvLAzQyjt70LjZC1yJSwP3y2pmOFCQv+A2nvq46suxKVbRSMnmKcJZnWF8eLsz4Zr2KYW3emqq7mEGN5+75qO1AHW7CwQ5WwLpeasFr/kpg3G/hWq9knVhXQ3Q+G33JD1eK94LFOGN2y8vHnV6mIPmYwWt8PG7tcLC40YSJdAJyKbux0mdDxHqQhttyGYqQ1WJmS/xqcS/0puqESbMb8i7Cpnwzo2LtWZrQpc3mu5/2GuQdnbdgBEQWCVypce8yB3/tBUeJDVQUlpygo/IC5o6PGI0wNwFJ3iVYihJAM0CbYA2q8jAEJJNzBFW+VaEjbAytuDhpVJrAGRA8G2QvvCLJ3u9t+oHydgYs4vOyIz5RfPMhOy9KAxqQvP5+oN5rYeg+33zYsI9MjAWSYKAbarN1Gh80huFLX7evdL/Z7cd8BhSp4wJEKbIzAlBzxvEmZ3vrF3mIyv0v4Lfv+JBvN54iz1mFOrsjk2LARunWSKwnz9Hf8hVeFiZCd21lKflw+0VbpoxnjtRrHW/RZn76Afyx1GPsTrzNIbhrDzBEndk6pxH5iKBrnsJotGv/8h1SX8nEJwMgesmPf7LwYZVtz8e19rL2vfciO7AqwTVh8So4sgC1NbT+rW9UL/106+NtAWOa3lRjM7FET2ZvwIrc/CPMTdczNlJjPwOlQRwW6rc3ZxwxtWdDMjYBUX3uNLEnHQJjUmzze0aBNRyME+j77XSKCLdCAPmburB4Z5dnI/Jp3RmTntk+c3B+AuYG7TQ8wFXqUn3xOGEyKQOIEsGBHhCPNQ0wtA0lhph79IGdHYhd51kckGhc5uu1KH/mQRgzR6zGhNziEJadg5GSvhLCtjZJTCPc/xnPXPe2md/Knk3RBOa/H+/pBsBUSjBZDu0wGTVRhvbCexj18WDBCKGIORtV0JnKbnIGRg92pzSTYJdbMCrsDwhZ2g4ED8Am4me/q7br3yZK5A7OrbpwgE0SoPKvlYdkD0xIrpWg0A4TfKp8xlJzxOGYvu8CigLNHtC2s2yl9+V0biBPMmgwVvogYWlP0lKyayntX+W7Wg0b4pDdMQgKAoWkTDyjknxaExhwRhlWiKfaCBKEqBeEnG193PR80L38QvRVMqW5CjXnbGJzdN3HvNTXNj/BbhsIyHQq0cnXYjxXBsonfqLrbb62AtTbfJrDe528++3KIwKpzeR9N0WFvVB71vOP5qIig/uLQ+ra/tSiA7N/L/eyz2PY0963n5LoFH4xjzJXSnwAONm28sUBf6HnX41lH2aN5rIqmNx1dOQIkuDOldKdf1LhMU/Y/5WpbdmmwgG7gkv68wUKgHvKV8t3z3Bi98ClU7w024VH6Hlgm0V73PKQNXe27cxQj/4CRPOKdK7u72yLRZTHCVEOVsgsYBpH0QIrwZ7hTLSxaR1+5VzwDiEgP6zSvCZQUFiEQgg7gvms8Zx/QyJkm5FzgFPB/U2KQE+IWJ5B3d7s9I0Ou8U6ZLM+SZjeJa07rU5+F0eaSnPcNfCt1Pa8FfuvNHCqzJqC1B+3eeMziJNYJcGLP5tap9j86Nc5ybfQm3crSteEYt2nuwrQ1zYqazLj+1S2xHDN4KNzrNWMBGTGFJLHa07w7GIwFuQdZGv4e1eWF4Zg94KptBhF4by+iZ29hfwnZkUlVqL3aa4RNzvH3bA6WTbnJUJm76hICRcY1I2pv+WmnEKTcKzNi9RhotVLrxd+ho5g8XEyMRJEnNvBSt/CNQraWRR4DcLWasyDReTK8upG9MOpizYt9qfZ2kVMakK4Qd1a9fiDARPnBbQzFk5mTbRwQJ4JvsVaG7C5Da7AKvmY7M2Wyzy/HSawg7ohD+zD11+JsoEdlURSLor/XZEbVA1/JUUtzNJ7WnxNBkZJ1rehAnNE1ui2HKeocBwsMJjO4eHD5ZQC8WhrcMxmTuAJ1ROUfL5YMt0xktWPK21KlFvAm2CsMa0vq+jjUSH9iBEYwUcRRNVEQ9rGFCcDkmD0PsjKkul5P4w/XW/tt6nT1fTi7++5P4S52QBDjZjTGIYz26uMz0pLROX95RdPLUBw7/mmYuv6mHDY/YZpLK4iePvH+gBF32vYBanK4M1UbgEqZey4HFn2Mdxm5Us2z0rchIo97Ggm1FxLFzooz9l4X68qhupjVOfLXozT29fLg3PacTab1snoL8JuSn94yINJGjN1WGN9TvaiayQxmS8JS/TsxWutb3X08a4ljG+UCB610Gpz2aHaQcegSP98aGChxsMHqFOMU2tL5HPPPngLWXhUXgtholBWgPExwwiKBokeQWn9jdwNhqBwYFXVimWfl18jO87aZrdSPOWovw2imzH+Z9UYHv5rKg2J1Z28CBIc9pAvQWjv4YZjSO22N5flg3rYyjyxO8jV+RdW2X7PDV3gAWeyLdgMk/t4dgME7stW9ewfUr9Jc6SmkQAd7vN6H8Yff/FLWFWsVRNOLQ3YPP3NxFaVcjmtBZ93GDuVDfIPcZqCnuEinluRZFoAQDpPlTlTj/hzJ8bk+Kg5SVmZhlWsJaWyiiWwNGd2fVx/k6a4Sb9+9qj5TpPkf7M1vhN7uctSEfLMyzGvt8K4hELUOOguzHch25fd3NivLp+NxxFznysL63CQ+kAk2CVUu4SWcuLbQphFxnix2oxB3NCVfHLXxWLEvEJ/F/GY2eUNbrjI1kwvDJB03Kcz5mV4E3XYoaruSZ3hYWszE9zmpBATmCugwSglLpRDq/9bWa3FUZPI6nzsNOhcZZiNzi0Sl2+oCtB5YxIRnppQJyq8cpDLtZ6URGda684In0bBIBQKxDhVlSxRRuc3wNzzdJj62gBDdRWNNMqhkQCKncYmTFcqtLxSMDyGuba2w2Yn8tg+Om+4lLyRDrDeCcJ8XQH2glaLzk236pOXDqeyoXzdo0KGJLZkaykRWA2l6V+N2Blz0O7DxmAbyS1rXNmDrd1/mz2Ot+IjE7w6Mp92LRe+9oRx769QLgSEr3hdbkNiJJU85ke5Gn5wbAyKKyBk/2jB2kDr4qtabnSj+VkIQcpKPqBMEneJS6y3VFXQC6mXE9oHm/CGSNBcjjgQiYySyVF4O9IaRXPtqxNTBKVDFuigoDx6ww/jTOQGqzMKTqUbiaz2SDztluAlnkl6us01XhhWFwAXq6Bps9ustJnXmpyYlutbC86CwXmngnnJvXZ6Qahrh2tiQN7eTEjeACsw48yyJxPTxYrcMavbM5G6ZnEDFQ0UztENarrtYQQ8tO3BF2e/p4c0OKAvttg27jNJkuPE1N/IjsZtIDRSx3FrRFxBUdhOMO+W79OWNtGeg5cv2WWIHSy45hi4VY529W/nfDp+FnHuSJe/06Ew6BNQ0J62FGGBHwRZgCKwNPlEHn3exrcup5N5O24qz0ZSiuKYBmqxftxlwyZz6kOfbL+OFx2xQ95lqpcYL7GDAXIAbdj80SX9ab/6JmDKThAjZFd8wCWIwWYhpddKr/+BPSKFw6P+k6Agoyjy67fNRLiBdVrgdIA3kCs5R/0w71TzOZW4WGSGBFHq8WP30c9TbMETD1TbitIA9rP67ssaSQ15SZkLtWDSqRPRLn9hych5MG13kdTsvLKso6OMdvApO43Ha2p/UcQNn4ULET8DywhhvTlutU5UG0EQNnXUKf2UgArj9ahhppVwlR3o2L3oi5Z4M66hPT266Z3dwltONzdOn81Cud6yXXqwZXg9kX+NJVukjk7uCvxUf12XhJB5+nFNboExMxe3hs/+d+bDoDW+aYlLWTy89R2f2QIU7GCd0SV1IGwmhb4L8YYjJ3Mau467ZQU2QpHcYHwndoFGcGaN34X+np1VWgDaR5NiooDJMsqnFUVlv1lA2VaPZA6edzZ6M2N3olATFxf2+/aMd+HxOdVdjLXSfFeuyRF4ORLfHWsm5D5iWxf2VV23U3LkXst613SGk18vk6oAKKyh5PJ4GMv2ArD6mLyg/uV6J1zGRqWAVai2exf3bromFgYVvFsVCT5gQSs7bBsEDDDig8ik3K+WHnAac2deBEHYSQ9LHLtRml+yDYcp9XZmw81sPIwGAGh5lb9SkQJBafZNSf6X9fCPbeC3uqdt5v/dp7Qf2Z+QuzG9eS7bgIc3rRNVc96nOH62j08nsIHvqbtp77pqVAk7llbKhHRpQGNk7KBrTJk2z+VWLQ9pxsmfgJxznC9Yt1669d5OwMJRWSJD75N6Pc55+qUC0DtQhNm5JOieD1G6TWsCBbdU7FPKT1pgv/Iae6m55EzLHyKbbgLap5AFGOze3blIlfVomKx1WOhOt8qDcZBjfSV5/5W1C0Mxgkydb3BYNz7axDms1KQWCo2LY6T4moQvdmiIwajVnQzzHSd/NlQf+hd0byOWZ6xIbaRDN29bEHI3SpscCVGs48AY1bpHtmSFDnVQiljfHNMa1f3y79AJgypcLZP8H+wsvP4BYf3GzndmmF0Wv2m/QyS+dwK4ty7SojV2Dhjv5APHLOlKhkTVuRvRv8s24EtfmirbJKcl5A9y+g++sxo0RnvO/ZeC7d9V/M9A38BjCVGCuyDggoI3McZEPrHla3WE65v+B50ibnXGHju7gqg3rQw0Lfvo70iKRYDdDEjr2SgN+Q4ifey2njCeti4So6dllpouddfsynFZSCQMED+arY9IjOY3UCtcSuN+7XSSPpsnXSPVtDjRebwy5v/LQNRJx9qODvDoJL4aJDr5kCZXvIdQuBU3eA9IMHx+tGu4s25vI/rM/qHTgOo4cI8WA2h+1bbY4GIJrRIDFGLObnDHG9sful5PFM0URNEKczrrDpGwI0pSrniacdzv47iNIz6vOHke7cHbjURWLKy+d5eoDar0mAHUV+8QGPJcAmgcP0ESGQMyu66cJ1FqhPyRGPHsFrL8ZAMz5I0sLQIn/4gAsnl/hD6Wfn5WMAk4+9CWyVEKUGTsFT946lrL9vYsN0sRKf3xr5eVmOnGcSQvt/zp0xgmb0UqQskCnGWcgGe84fWfvI3AZlSrILBa32NOl9Ex8H1XtAAP1CSiSoJ8yQKHonpvhxg/ymI1DH+4FDvaCxSK1USKwJcLTZe5LIS1VPuhDIlKoxTsewFMZB0UiLGcEeJq1SurPhOuTxKre9EuHtWsGUlBl75Jfpoth0aEO0xmvL0BoIqHmdUDCJo6fnFHocQth6+1aRJGQGStu2lWeDKaSTWe1WJnucDg+Twf83vKG0luwuLFJv6q1YNP8J7g3Hazz4rVSBM9DuCSnIVT+Wif7DDRjk/o3cbWOBvd6d2dYLHyNRRT6dDYGMNzJjV2ict4NxRHuV2wW7E5sAeYK/J9tXSsztURrd/KfPtX8A0HDtyoz7rkTKqFia6hdk9xTm9X8kL+BmzmtFJkCJ2bKVeg8vOJYBiuLQtJ9kHV6X2PWTHt/cjMl1e33K0oXsuZMA+24l9ojinC4+EJDd58Q6zVFg520w+jirDeMhQzFOAQ8SJOM23YEs8mbcTfdIGeTk76AWj5TgX8d9jn9p+QHTfR0fwS74xmIkP3Z5YFQIWNicgk1qhtbESHqbjYQtfX1I6bOwzA1ax08dS3PxxB+DB8ZgOvsHbxI6gKBksh5n/Rgr4HvoYuj8oBIN4YHUHR5Pt7daFwjwRDmE7o4XeykfdUCAnySZmj2HtALFpGuo65AOBAqvBxM+1jhgB19OMlsbBqo+I8uxwoM6PqxGZFTJypNa1OMG7BtJHVlyZIb4vu3JyrORpKvAPApINlr6i/6CPqcvLuI62egzidFT7rtFLqTUH/W9GCicO/Sex/jii2dzGaqFmZrgTzsVI2sjSFBsaPMuGso4o3yZlIuOV4Vpmbp4ejnpEO6edCHaD99flQwZbZhpayDNAC4ehnFHRWLu6imhZNwERD4q6RyXC6N4mqQ4qDmVCsBNzrETRhEBnfrP3XxatiQqvpQ+1NBWNpGu7FNtBAIgIozmseLy5zL3Ef0M1UdV4UbTakyjh+yMBK1sBy9Uw9EHIKt61vB9dxyUhiVTlbe3JbBSrP/rTbKTV6bjIp6tMm5MwsMEgqdKlfARyHShDjct3WR6EqMX7NsgHfqpTH4yIduDrx67zWAI3qYcgI5jJ9BgQbZeaWlHppg0PWPCy8nR9ZoAxezU9g2y2UdVuZu+PMwQ4COx1RQ8L9HkjoT3gfbAUg2k6No5OX8nF3beBmgP9+j3cPZjkz7bkPbLewirfG/jEHK60vl9r8JLcBDfucAbZeQOHYy8ac51vfjukuoaJ69zpVePBN+Wae3yMYXZjTVEoeQEdTcUmwtRPL2u9eCLtp+zdYobgAZ/Zt+eVQVKQa9DWkPlX4P7NtWVLWc3e2eTqFF0+v97MHRJfWlv2hv+CfcAnhLIjgb/z9uBOX3CM/Hbt/+VtZ5cAwMfDHbJBm+xB6DKahjdpT8yyMzS6yu8+PXkKnw0ly6r7TpmTxATL8wRr2TWUfQpfo/6VRvLqpXmVjlTQnQjWTRwcOtraUxzh9SerD2YcwyowWfgTAIYS6Hsu1NXpGAoDTyscHwgMLMNHzqW7gxc2+2zRii2dS+8wDwKanIPe59QOBivhXFl6ymzwr6SYlyblzqC0GGxbPZoHuaG0k2yA8v0IglIpb+UUwqbk8oaI5aN7Z07UzwdMJdSl5l/gdKvKZ44Hn5e94MBLbOL36CRehPkKEXPm78fTE1yWxO/WyVPh8kZnYgOpyWS6iviL2IkIm7lTP27pVhkapbIBTrAtaEXam1l/1VwMnDE/90VRI0fmEE8MSEqCNQLz8dsHbqgzJSup92lIXk/3ODWF+Zd4Qj1oNGxZH66d4eKB1newxslWInFl/iE9inWFen6TO/wRGg3d3o5CQ2w6wWtvpPu6fwZg5JfRFNGLzOX3vgmP2KK7hLCxKkAfrMf8sOiwDfALlQicT50gmlO05sgWHI2iMjuty7IM01u9YNQFrWvVFkYolnlo2cp8lwsYuhz3l5yAsjboL/fivqx+d9kOxfDgdd//OzJREsiktyc1fWRVqw5eKID1YLbzezQaMqtzNwcmMXj+2wMgZq/Vaq08BeLKYuCdKqnOCSR5PlV1rmrp1b5ofu0VlF2iwAwAKzx/lXitMsNPAbgw5hKq/WrdE0eZdhTi8ePBiJeC13mlUOFROYxT4eErJLXi7fVUzFcQX/1F1J9ZMKosv0l2Of3EjmxvIk/Nq/SpBS7w3LxtGEoUnsfquVg23epIfhpZ/NAoB6Xu6cCbbiHCWRrYYG58amnX6bk4nG/f+3sJV4+RY4LXp2iQkRcA7XpB6EsuJkd8GY4ODqO4+9aRfHM1c4M58n//0eBUDZ0NlMv1STRUSOV1z8HFo6PzMzMBfINVkouHvhAMU0D/eAM1/AJ4zRMIP05Jx+hhbeHz7bIQK/mX0xENuCl7DlKmtthHcjx8yI98mjyzr91BiqxA96uojQKZ+WXYrzadwHneHBedjd94AdZmaBidVTQwzCUP6EGwuRo3qmdjyTfG4srS21hE//Ke5SVrdeq8zZlS05m92soTWkqaNmrAY2DE4TdVeQvOwTqo+FW2JCPPBiZN6S6Qi4WpK4NgRDehUMpwK+LXHtP3LHHfmxPjUfLmFAvpWqPPFOTgjSLB2PBXdzTz5pqg9RdkZpvfbbyCXdXHJSuDlNy27pO9otzNg0R4cMQwWMMa5616dDmRfBiLlQgnd5UrjhNv/R2MXHFsBrS4sK+6SClo0ua8E95gkGc/e+lxyo+GD9oQCbsSqeMhGiJQpvYn+2V0zFXNdcYo2HPT5uRxjC0vLnowVgMzEFrkxtbLFn+FXTcC3uvn2fUl8xud8z4ipbHIHNTAnU7efBQ9DCFiJ2ZxJwvJFG1e9hkubABcxXXR5aoRZzkXU4hg7RnGjjzT1LgriweY6SVyMLrutms/p+oWndrDUFtwkIFzYCm7RPokQDivN6tR7dGRFApTpQfCwH0BPb2tCmoW0EWds7aVH8e4BYULSgJ33kfBZvp9b/V57ZOTkb0K04vsLHop9n0yFctDVs44yRUuIDqbPQQD24m+DiTzUyN/S950MXalzhbX0gJc+CO78S32O3lCqjfsXN5Os8tpgeRuA+qnvBEm6kRIrQkK/N1+l+vjhv7s6yUGDi0fej7/Ba4V0Q5ec/lwl7+82QHKhqarozRhGBbYNEVWx6PqumCRED3TfJOdBzsry/L7Y2jRY8CBcex1w9fxkwVpVPKcKPGSND+iASDTl8VQNonT9WDgx71ybcgGqPiAyUAWxW55k8zaKOp41GgZmINIw65M2oktEP+pobmycgZhiWGOprtpbxyojIg2rGVPdkaRfYz+busNMnvI1ry+BS51oZO4TPeucdKJSY83oRLqHQl3++d3o03NsFLmkquHecfAjqzuV3GitYQvdAU/jrQkPMOee/lw9h4W2IGhuCsV1iAGXMvxQWjcZ8bCfl0m072okPhRSXnG424+l5R3p9T2GfGx6iKG6iEQ2wFQJWfTcRIkTKnGFXRWxiiaSwEnVckPU4GrS3tL88k+yMp/lHnZ/lQR1R2rb2A2es2cRSSeGVuq4xJefvnaodcZ9ElWghvl4uRnyiu92JPCrGMZzOyPKItKCUYYJ3lXQoxygHO9B1if1WJ+ovoRNjyU0nVfXOp/VIAHzMF+CFEKrDcegzoVCeqeC9BbnJtb2Rook1E0I2oaT+8ucoAia4q1S4WmnmxOc8oHtTmW99tqNjTSSzlF+1OGby/g/g65UJwVRHbQbhffhcbKihPzho2l5g2YgpmXBVv8mFFdhudVaYXiQfZVAGECBLrlSOEjjP8yTd8ooYUXUuXNCKRBaj04LqgrAsHrhl8smBE3DAqC1W3piLccEropHjpCmxDDDSA3uedZxvLjgxcbh1W2YP1Q+NTGmzdOOkM30mtLE5fcfTle0A4O0zYfS5H+g4ncpKgi6Er//m+vC4l4d4RoR/Nr/ZfZqnsdCf2p0/d52X9BoA4+lO99HezwwTzPIVM9/cZ7MsmvX7lhr7CYKcbqK1QMfdo21FkOPEB6aQm7pznBtJYTzCKLdRIq4mz7v0ApJiOejHtHW9QjF9K2hTs231Dv3eNMDHxR3fQlxG8iPEGQauggGxdXlQvCsHc6ddpl0FLvVoNApq11Y/T2Npgs/oiOka7uH37Z6/z+Wx2w4TdEl9N+/H/YtJqTH/IVX8DgENouiV3k479zEWhF1FS3JDQX4P0pnWUk7IF5xFql8VRuvzIhxJwTBboeQdKPeaUc8GPJXJH2gB2pjPQIT+fHIbFZWflkVaUzMNEHRloPGOg/y7p5s4DSUIy+JEMCJ/M3/nLTtavugOOLgRo15TddB45ev2NCChJV4tWmdqUNsIFPCgnesmR3x4Rnblhng3aTb0qtMkzub3hUHJUBik59BgjE5r5H13+DCoGkpCmq1E61GLtnHjDi1xfChCEHNPAI/UjclFf6kkeQITwSTj5ihdHJueN5Y4aHtfSNjwyk9zaHXIsbYBHcmXl5NWs5pkqh8b46q3m5ci0ii4JIgTXws1zs8vvzdMRlZlMJl2A7Q3foVWNqzIZGFhH/DMaOcl1bkq3rbrtyKKb+eCxs1dT48DVLmkik9A31XVjYK0aNjG+wZIBSzJpfvraJL17nSIa/YsZa1Ku7GBdikNqjUiz+XZd/UAr+Lv3qfc9kcOeDDmhEDc4NiRpEt9G6XNGv+uHRhtCw1tXXf98SlMCjH82wvSjeOVzqs0eRMOK/QRER/A5esoIAPS43pmFQZHTfetmSkjK7ooFPnaB63U74wOGHVt+ApPpXOSsyF+58NXqkTEIEv3ntGY2BeHp5C5yvOY2E/jlGDuKgAQJ8Jfd48KQCBRhIG4wU4W+I97RoqFOhjSclD4QRfyvxnmDy/PD05ARuKuKu0tdhDdyY1+6vp9hPGJ+sJ18AAJ2SiR0S1C8kjlOILsOsB9tpM+tCp1UEP2oiWzgpZRnUyd2bTZPF11UIiz5r6lOeH2yrD/ljG6ZlwGUlljZf0+XXo8o6rmF2GCO/QJbdqB3OZd8ssW+HS27Vr0zJd7Mw2xlJ/4c6jE0yCHUB/zFbX96mN366X3H3MCSif8ypMXjp1p/Z0LAg7dpfHLvzLNI9MVe94Ui5L59H3km0KbE+nK4f117TKbdwRnbrvM+ALu4bQKRwswzn6to6PRsIqWrjgQSoOttJPamEK69jX07/QpDzn/oN2mBs1SxIgDmZTxJEpIksrqcLbXNpJ5cJRUwDqp2uSZ1nVqHbci/CaBiWlDxV4izGaxz6WBhc6PptaU4cPdyxVsvM1Wldkj/hBUOM1qnesCB7s33nj/G9KJh+ORo/cHdNnosJxFdGteUZUIlPH1BzMRAaXgviXT50PzbAYevZdhISVQL9r9XUCHugQ0vO7eU74kgSIQk2DwuJ/a1NTWSVi3+uihlIlIWhcVZBDEWDoeX18f6i9QNM2xwypJokGiZf5Sndq2AZc3rF85slohGf0Mfbfz3hL8HYROlJLogd9XsGVzHST4FaHpwt56lDx6sW9ptTGXkq5GJaN0vGNQX95agy6krsXnjQMHEaTPOaGJMUSMYIu3UEdSjVt+EcmAuXZQFm4NQQPSd9/gSOqBY4sj/KkD7aWeNzwAyRgReEwMTf1etsELklC/uiIjTJPYQgnCeGFO9q4nQHAMJV7VsGcEy8kGN2OWvvWOjD8AWB08+zmzcGUOfZnSf2Ng/zCBP/SR4B5EBWGaIMmBtXUMGf8mKbVz09P4LqE2aAJ2cJb+FHokTjDS14oh2hyrfCWfCI1pcTpEJmw09w//ME+ISVipf28gXjQ41Lq1+uuYSQV+kjeRerrM8njtepKGOMM+e52RQAg/UjRjfyE7lw+4Zy3iwAuhqv11aF/78bZ7e5XWYEjI26mS59079iBN8ipHVnFvmWirkNE5QA0Z0wKLAThBpXBjUlLyzwFnSk9kPbLBRxstTHaEK1JTlkapHiXMacpuCXO/CVrkOazQuZhu8JbBKSSgdAr9rwCATcAjB+qj7YmHaUCStoNZ0B58xXH9O/ccQNy2UkTdtDuyl/jA1o+tQADlr+CWxam2CNK00iPc6v2j12iRdSspJuIe1Pmizz+Kn4KwyE05nf3tHmvcY/vnkNZ6b/ykYn+W0qk3NXjlTNlM7jUB5Rko3enNohPTI/ey32r6mDk3vw/zNaoIg7aXMrkI60FCl7ePhMA7pq1MkUOP5jMEID8saTzFOzvnUrhVacyFvTcCxgO/z98DIqjTZ2nzRVWK+jxlSvSQO/yhCa8dlS6WRf9uMiG4yGvzFRIbfcXRhwtpTtTfpmxMwdd7h8QahN2sXqKLcdBaiQugLaqa/kf9DnXRONiymzYthmU353ynWKPR37tGSRHb4HAEyGU7si9Qs35kYxa40vcepSD9RvcHstIIYeRL15+W44qppUfXEkY+Lsmb2AWf9ySLWt96C8PH2FWQXNcKl8gxeEhhtXGYa9ws6z9UhzvoVkZ1DVe0eUD3ad1HEiTtl3jxrFVHXVwjVItVsPYCHlDVZAm128delHVXdrrLMWOfwrS3wjYeD/zLJQWDa2HuLM3nJZSu/hB9bPin0VIvMiZPeZoHGQVk5lQGV53XtY5fjWHe4DNSZth/DevsoyADrZyzJVMlhF2+YynpwZoETJ1z0UN5Gmx+Zd/FzcJmBf9tXyjsMrzaGe3GpTYqSquhAAbZKPCGiaNqTBvR39qhGwCtZi+xausPMh46XkdW9vFTmh8q5wZLtvRU3Z87Lf/v6y5FTgFwPaYNCURseKiYlO0iZDLT9eHe6jg6Wbfn4J6sHddbRtxR0Z4Bw5rWvtKAJmdRKStHr8PhBs2hKvXMHLzdbJuQ7vO4hImeJd5IbU03Az1GC8ZdLSgdMmy3Xf2Nk9cRk1gdHGFlk7KJLKRZ88ayn3QTQqwcpwKdiIMqvh96Z0Fpev5F5hhq1Aqb7jcmlhyXmX3dkey++s9xRM4aB5I9UW3MTpemOmt4U3xBH6774YWSyxwI+wNMeEU2u3fHZUuzjP3fItPT1Vs+HiYcVb5xiPNi8hY7TXkOCTg7cTs1eE6rdRKv8vqieXWVNiLh2qApy102vWBWU2qIrcqBexmQC8dGSwMwxOjBh/NseYsf2gNlHldqrJWbWoEg0o0Wczwu8b10KDzTmdcpEPDIvQhsteCLKFf4JSSeNiAn+/QTpaRDg0UJ0xy/lBzbVMWerFJCVrW5YPawd1eI7Q1+Ac5sHyCtK5RKkyi7jdpzvLt+L5rVthNw8f3uFN9SYr0nPsbjZ9ytjirvg9UIAmJGk8+KMBWK9kmGevxbu0jQ2IBTFvSz+5lCnfuGRdm5XfHvGDWYyy1PNMUnFfMYg6gNPte1Z0Mxwsn9+vYqTTiCoxW5JJvnPMh395S8szC/HVRMl5pOwW08x4H7dy/myjUt6Dw/gICRXG9rGY0JFRzignj5pwOZYZI+w81vNbEwq4QA5Q81zjrCR8WrypizKrnHLR2XEdCJlCzpYk8199B9lkMAM8PmwdX3McbJ0oLUDMgm48qmmBJYN5g1l6fQ/ep7bQr5GfXbBw99w7AdI8ZrjZ3ZdsngQDC8No5sb4lMZZn4xZf5JQex1XvptiRZ7nDPH/1lQRK/ItPPor4Hk9QnpJLMSiPPiG9LEhiMo2YPwSiDliDuWA5woDMNspzhH4QqpR2CWqr0BYSpyRxnta7Dba7OoqLyea5GVdHGBSoQyvnO8LPAic3nqn2DavCTTgO7tYTv46c+BuT4qvH+Mp1ObrPSlj3nbqF2BZy1GOuNsJIUU1XBsWp/HZK/bX2L5PyEPdwsVOtGX0BrXIO8QROKTGr7Xp3X93C/gb8uYSUGMxGSJs="
