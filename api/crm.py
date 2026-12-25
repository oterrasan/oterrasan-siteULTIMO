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
EARTH_PREVIEW = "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"
