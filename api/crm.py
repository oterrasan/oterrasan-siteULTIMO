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
