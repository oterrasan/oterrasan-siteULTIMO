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
