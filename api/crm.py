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
