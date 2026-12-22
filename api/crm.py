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
