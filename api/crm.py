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
EARTH_PREVIEW = "0DGGnrxBYmpqo0CzjZfF40Y6odkb2DMVMVaxa7C+nfVSlFd63Jd03m7xo+XMIrecQnDmYsOd92+qao/dAB8DH9AGknA7xdyhW7h+AR+sXcreF3RIsOGDndqYYBkozC8WfyaztN22XiZV1iehjMNKpvW6bZOtgy8oPjGvktKO140LqZYk7GPS1DKLH1Oc/1ZrO53A9+4pC8fBbUsDf8MHyGRaMNp8xnjy2CIeDFb3l2mp1oCF8zjE4ppAS6wcF69xKN6Yv/QTYf6S/jJa7blOW597I3nAuhpNnHRx8rwf9BuixMnp/tw7L+nxMG/3JtA7WKbr5NvH+4VHJ0QO891UZ3tenaIM65E03PLWgZGY5DFMPQ+IiQctcM/pGQv/ck0fOS5DvJoPB9Pn0p10OsHuZd/av8gg8ftgIgj8lZ4Msxa8b5rJmlVSZqOL0bRgkOyj4017jQ79nSr6YToSLXrv0MJhQl89eZCSUv0UmtNX01O7D7LSMfKlqKLhv3Z3++/UeThLaJ9cRHnbddWcf2Qim2vURFOQwxA1T7L5cLxncmNiORCWn7c10Jhik0k7rPLCNPDG1XXWfe2WBYZyde2c5nMdru9twstiIqXbRXV/iRUaOiBffsa1whe+0TrD5EcqT4saq9hb7k11xzMdaWtUB2uC7p3DXN1+bopEShpVUQ6F5psakpya+S2+aCA4UamkIny6icTpLyiPnARN7KNQPUGJ/4q6/VnkaXBzWV+H0wx6bVi9s7XI6TEteCOC1BJFKSh9gWlXD/NsVazTydr5WD/x7kRJ0UiBddauD2+qCixlOO4g03e23s8kfM17UxNtnzb/gNTFMPOxAF3/zD8LLxyPhyf2QRUlf4LybDSgpdXvaB1d9D+FMaLAr1KRUWeWyUAksqR64WRfodmtj5afcWj+5ZP5BnZ1tnSoaeOhmfXXHD/D6RsmrZ9wiLdF9CC7uHGuIdmw66JO106tzDNt+guEwSlge4fC+fvf9H4ZqEDH1N1ZV8dahmLoRIGO2STr2P5qH0EObcAMblVhJI4Ey35AUlJ8XJS1cGgnYTC1/cRJK3AQAB5WeWbSNlRkD3LLFa0JkViAfhbsCyKsrTrrdYoCgLZWflhe+Onl0xDEH4t8oMFMwB2LL3yVhTwCIpaK2T33lvKCxlS2C0e5FfBbqsVVcraVdSBk4L+2dmSHdRMzSUet8kjcpM2HkGSdNxAva6DFOS/pnvX+LeaQ3hiUkuSoUWSy42DzFjBC6AaVHwIjuIvr8MEo7AcdY7btle/yFM/y3sk7Ivo+EWsWShbHJ+gHNvrNZmE8d9rA7sF7qk8jZ9WrU6Vz6yGdZq/2wOVIEDvZkqQalD5UnCiKF1u1ZN4tVXD9m5LJF522pZt2K+L5rcOlpHVM6jMfIisv2N9xhjJGrLLXpb2q1FMIVLhxLHCw7hU8nV+4dRcM7ln20zJPWBkDXbJjUuUxFBYGvlui3RPV68t1W7Lxs4xqHmNNj+A/8Tv0qu2jKh3Li/q+GDk439uSA8sF8dDHDNZ7ZipdNM4kRLA8LdlZYR6WVQA0sjRAqtzH0k0xJ/0DeVHlk+MtSatD69JWQZyTPDiCznQtGeeIm7kkwAdLLNj/mcMe9/s23W6CjCO2KmeTSP0DuCsZlKfTWYf9Y6h0b5gK13Xqr5lgu6tdpaFAsLb7A/137xjdXpfh06mhh8RGq7zTDu1FwjAVACf40uxEQqs3AhTnY9XX8gAZOlgs/bholT9I9GxH/m5rNljXIi0N4R7TY3VL6EURs1HmlDGO0u/XmBA7nVOxbJkgE2GKiHY+67NqswawmuwayrHxJJ18z69WMVIM7UzxYAkzgThrLBiZWdi98+0XAoof/CnFx6+Gpgk+Wc+XO8LrB8km6WJikkvRPNXxCfd1VFuBBCFs1lG9hxmM7Snz2vW5b4CnC3sCtp28+EYsj/dwU3HffPurk0qP7WZpXw0taafjswrQUE1RSPiAqvHTIxCu7giVRlEj8vVio9ovxFcfQyKZrCcJY+OkFU52XUn3nPf9SacpnGFEc+x5YiY2HXCFj7tmpYQqIZ6HlicHmQ30DHBbcBJJSuxGSnqMHfsFKFEAiCDdQeJTjvfNdAGN2kt/7rJbu9UzvUblnf8izyl8/EnmB2H2GCpqqukya/ITDcB+8ZNRurZ1WbCuKiwhvaCdu0PON1OOWJTqZo7eU4R5LCovaFRY/7k594e7Ds1V0TOTmIzMq/4QszyMlRHdJyhRn/D88TmMtl9GmR6vrmaHzKehhtmD1OwVh6eulfX6j7Xq4kiZUH7X1UnvFyekb00eYzuCmL6nbZiJw1xh2KGNT3nkI1NoYi1WQc/c+S9nTanxVMZe+goFJ8drpxqdzo27ivQnlkbDydryoEcIVQUWx8Pztw3ZuM6ZDkVn8nb5oEshiPihFQlJ/C74EEhw8OivoHkP5FrB9zu2w2KfIPu9bK01YkJROhOhKaLjA5rdCsUEyDRgAJGxI9m1skU2kWJx11GfKh2Usyxzd8avCseINU0MXJvKyGeqe8bcsQ5t5j+vR1Ocznv8GXQQ/eF8DQA1laC2DhXluYAaUYZg2wQM//NRglcmz6TfJScSDldP1CDxroIJXg0b8hwWsC+nDE/x5EgaEDApZwNrKqeeUAiIyKczppR1IVP1WA52bH8sVaQjJjwfl2TAJ14uiIV6v7Grxk8AWM1FvsuWaVeKn7GP2ss8DIFTeWBqmyOk2Pv31mXFuG6gvw5ceurjnq5g5Qw3C62S4/jmOxUOlS/E4x63R/gZYmJ4KIOsyHZ3UfI/214k/01GhXuZwPZYB9cua4XWS5rNFh1iWoHrZQKhPVj4UCOrnjgxndyccZVHgD/TV5S16F2QqxmGKR5PNLt3YSZMYwCZS1g16RR9dJMz1JKEoDeVQbKS99xAK9rAd5LP4IA66R21VJtbKGwni1jmW0zD7adwXw/QqAjBxZ5AJOuuf/rfLqDeYREOy6QrrtrJ/wHadmh9aWzAdP2IpB1t1OLxFbIj781nURi+Ip5MV8qDNyKX0eTknGwJlUkwJgpr/htYqgSQumEsJOiBs1xgC2Tv4BJj6njRf2I2mtI/pE8E2YYaL1xTxRq7GjogcPMI6OhDxzZiu7kKQWLuaH7sFeYL4ppq0rwPcF68meJR+UlrEQhMqxYqlnAqhTIkKGwH5u897B6oi8h3Lsm1Xar50JjFiu2eZ6HX02siR93nl/ylrz615FQiSA9swdRXJ62DH4nn6o8ix0JWM0T4FrxabVn/FbgxSIgah2PLV4wjd2f/tj8psEOFz8GZk4oGIvuL/kHLiTqaGNGPfO+jwi7BHClLfNGIcEKkk99FbZ2iuEl497frQJjMxjPqrqCwlwQJsCmB6nF6+oCSFwAslqy9yjgXVRs7HopN4vaalPw3+agHlfoynSG0cpulUfM7YHFW8MPe1/MQW7HLhvFFcjqcP0XyHQazzR4UP5u0wRNbwVgw8inXGwHHtRpDq0SbDU+QrE8Fa198swUSFyaxRNgyoML+G7mO4za00SpkVljvNaDh6GeFPWmlvSBO5Wa1Q7Bw/MYwx+dPyRr1vNrCHEihQ10p3joh43XGbEyzJiEujk8PVOcCg7j7mLvN0K/pEu2U/9u94oZFWyq7hvxIDdAj6S+zlSmSHIifx3I0HusVPc+yOtPEbWKFwDdWHwz4QmYYQR53ElbNUmQPHkXMGYQqPBQtQRO7ednc3+Kdi0y+ghq6QuIFnZnnYK8I2VjrLgzLndqY5uFXXoFsXkgEwiiAPNZHttXGqiUeemKF/nnPRt6iUl/sSLC77O80qhH/WWX8yHWtDs4DGnWmv+OPfJuXBjxe0HFOyslJxnEg0YG7f0DfDZRFkLG6W8nNhidv7z+iYhSEVPcl4klcx7bQorT15CEGFn0NhRW7iZvqGYKp5mjC7pJhgtXsxGjMEXyIlmULgjq1/mtCc/XLKYqrBN1MU1E/atZS4E+Yj0vswAzuplc25JlMFUMIJtgtmIBSEisVVsylwlFpyHzil4Fj8CTXz8lat46C8kl7H6kjitn6fanYNXMs2dxWnNWOV3mz+v8uy451GGPW+WImQOB0x2mH4yskE6+OkGduAE2/BxpI3bXGeP75DS1UG/qTZILH7hQDNVNy1G9NIJwBqnCzSpr/H8GxwzcXLenbasWzoMfSzOPajHsshuQot8FvTTbmspcBoCdjBem98DynwxY6lR04qi3fGIACfbxm0uxx0waThOm9TSq5CiStzeUWjxkHR1a6BvUbFF7nPJglQw4isgMgJUwvAynLeR9V2tv6SM9bQzHiKJtHIqFjNQNL6iQ6BYf0fyGkueikvlAZgyaW7Lgvm7tUT8T3KUtzzvlGhFdF+gXaEoz6KPRZU8VP8SyF9yxHqRbuYl2h2Vy29QY50t/A37pVo31T8Z/Bhad1WT0UWZ6h8w5joXJ8hB4aV3M//aFcbblqsjhLMGBhGeelQ50YGPHobbFPoB3ugeUMYorfevOiNNnzzyeebHjbqPnLZW6HFMzUZQPCVthQN2X/QSt1dGLblmkg/cL40xyA+fIlyweX0Wvx/Xtc/ec35ftxq3jnkuxX1Q+BmK7copDlGPYdgLq6lCiyI/2+dtBqNdv1ktsDbiVttokUTc2LtN8rrtokr+NOHt21SqeAk3m3vH2T2UprQUsEw6wb0axbDybXELrUWKLGvqazPUGPGZShR/+G5QaJaQ17kkbZ5bmM6I7w2JzxvgkT8dYQUTkIqWds65NKz76YWWsk/j+LoNn9LmGWIwx78OvGpy7QHNEj85mqMq/ShCtb/joUr5tqdCRXU8BvBAiJTaOv5gnaiqoz83q4kxelv32AkB6vkMWmOHGwxKl2soG6lmkkzAuhrQH6RQS1IiamutWDNUI3PS8fozoZl/mGkIUIe/jmNBlu4pH8yef2ncwABynPoIX9lR3QMHLB7POKw7Y9H3XXjswrRr+gpjlgY+pJyLFJGWxBkeNUia1R4OoxlQmK/iNEuoCpT2Ubyb9Tr4D+tudfjyQA9HXdnMdatJhJ0cu1QMC2zm3J9bW5Y1gNT8r1KqP3mVMma65uEoJ2am56+HDh3UU1udro/Wp19jJmI96ov5fqUfd2OJ0K12B9IPIO4UGI/8ZOPQlvDHKRx5j0pw4v3ewHwB45HNiJYzIKfyEJKf9Fx4UaMfhUJNMwDoc/+FvNT+RWMWBBXyDeDP21z6GCtX2eD1TKcAG46K3ooEv1ASgPH1wUPxQ6bN6gSDk1JPAMuztYGL9mt5HQ+RIgZibFcr1zf4ZBq7Zjl8deMK5m69OTIfntzG5TRQEQH614VNoi5XhcZBFiefA6KJH5j9FGpH/jo1TCHGGGUEML9zSRcygyn1FLcfAuOijoXYBoxTBWmwfPFmdDAFiLpaTsHEXoCytMhW0R2e2VdDnhMXKLv+zhwqWByKa4WjIQ/d38aJ9VQC8EhemiUtpazD81JjjpklkqUDGQqLQuewUNNSe2Tp9EVl2xWtxEU+dttg0NohXjbY+9AzTjh+ekSdTE9HinEov2UDDG0ofLPVUrdeBSAFPAzElZe4uuRxFWMnw6/B5ynKBcnnmUQkl45F2XhzE3Z3XJIj0/p75qpcQUdKibjp6rTukI6/B2L/xtqYfhb8Kw7Std+Dx1qz2actUynV6JfMd2WUt1fXg9rGE1uw4UN54NrX23OyoPebZIYZUYAPb5OW7Cq69NSh9ewrnwh9hDMoAvyPPiQFwVLqILPrFkp1PUX4cSgEJkXQX6UWs5Aq+Ti58WsjP+eFLg/gh9uKSE4kNI62DcOaDxbXGby/Vd6HSBJaZ6jlKKFa0DMspP1mhfWfi64crJ8X7pXESintHWbBYFEfWArOYGJF149bDEyHTWd/XbCCwgL8THiklqnkCe8659terMaK4oLrlyfKDRo6Rbt3ZepBaTuJMew2ImXWXdDG0CIQBtfgNMWhH77lSZjR8rYmDMSr7idoNAjrT2Mnr49gtIJ2Nm36uHxl/mpG6/FYJXqPZe0Wf7sqLRUOjrLe/hpdD+AGWFYvbumlAnIewL61mhdoXY/uc13QbclKUnckWylKpGInE3js+ok9S2MYqfnG9D/I4WkYidAZ4dI6lq9r1lEyifh8JTrwFa1BF2i+6OjQcDU2j4zZkJS+m/aeQD6USImZd48TxhtemRafPbteY6I5nPy5/rHml+NoR+08nKPzlX7igRKQQIDPNNvwne3heF/NTM56DTRNQbJU+nTUKbIyvz9dgKNPVeuRtj8aoG+nEIqPorE3Ai+tf14LeuY0dTvPiJAeN16WD/Df65I18/aA/Y4Op/3fbcDrq7IpRgdk13nqAtDGoT6PmQV6/SCsbkEbVa8GsPs9xX2ps+8j9ddwPRoRFOrwf/+bcIpcSUxOeNwAFEZQzs/XrNhOMp8zZ820GrUqR4MJonZ+D2RGSElpLL/yKRPx9fLX6n+Vm/IRgbNkhAOfV6+Fi9pjpTkYUkR8bUHiSH60w9YVB39NP4iT9pFkVN2ZmndOFKu1gYKJv3jfXmJ0m7+XzRrbRM+LylPj3aLHIScY4s+zv3tkSdjVLKxbf0i9lzbmBErX50X8V4ylfLUWRHIZHE8JBvJwE54ZzturMY5WP1sa5TwhVnammrVteTD4zcf0JzjcbnjzN38TApgTV3B/FCLBBcPRcj/OVZSooY34VetrELWVZZw8ZVSophSFoKcLxi8DMWV0WC+IK9o0+PeWSLWrW2rK98STXtOGA0BCJXXtACP7C5AX4WZQnNFaLyq/lKT6QIAxeE6593TSh1PzH8tnE3RDyBKj6bSHuorms5jBhz88VOh0KqzGWYoPDa7vgWrkQcIZ//bfA11E8vHQxT1bHuaJpHMAKnQid2Tra/GOmsZ1hYNYPi7D3Ey0bTI6SrqPkqqUuwCyNgZiuqHoJfitoyNcUEO5HTjKyjEytx/41WKUWQV3aW8DkYoTF4iMald+lOphiEVIkjZSJGBq/WIKBAOJFe1KqYFasQzzwL4SHHqIVe+5iwD4EUTEQjgJtZajM91rkqJyF1N6WzGs3/ZamRZ5cFPzp4CkOW3h64seqvDr1t8D1Wf4I+nei03MJ7a7Z0z5Qi7eJiFgqZJAX9861vllCoHUnyNZGO+76z+MhlXu/8UoMlqfFsML1yv4oM2jZXCoXoecKD4DddB88e0KkrBq0da4cXTAcKExovkUk3W2YXt/tp2jeHSBI46ba3VFDizi+Jx9JF8tbm34i0ez5Y9hFfCd36NphV4IoMCU+2iy5wK6e9OKMs4SBpa1KCokq8mGODMznMHbKjYVYsHeQ+uaIaMMPIusvOE4gt+u49ooRCRQpbGOyM9N8o3XZWbW/uofQCsV2X/1PDfuZjEPiMLMTYeX2zHHkdw5hhnxJGxzNkduTA1X/9cqLcGMWdE5ILw28J/Qlw3m/fluWBXr3A+RMzZyxIKxEr8WYFpLv6E85ORY7dHJvvWGiGRznnY+c0OCdOr/4YVXT6yfpeCdYtilW1k9LWk5ttzWAvNqgteeRQCxomWT4uyY0hgOWcw0QQcbj5YkgItRoQ2dfi/4S7kJAcvUscQI3Aq2BxPllnQRg3myS3lB/qhSQBD9uub9W9qQn2jTRFjjuU1XML1nEg7ZbO8oATAZTZ8spuvCGAcEeEDUhiOnEy47WaLln2uvj61oRJgO4Z8PCzI2FUIIbe47O6XB4vMvob3I8SpI6ce4v77y7xd95XHfSIR7O+boqIhDtLMDBrPWv45L+L08A7T1McdO3PZXE5mfIEaWIs+f1sz43JeTpsR4oM1cACX3GL/k7frGAwitoQhzCbcvtoKic25xTP5h0+mX6oZGerqkFLu2YSFwHcQUssfse35bLnUc5UVIvVnoxEJo17urQTJ8TDWS9Fw7IQ/gSi9IJwSnQbUrOuIIakB1FqA8iXb1UwVSSJ2pVMbHLIWnTcoNHQovhyIquUJKIhtEavrBbD9iKgx1KqTM4H8PUZ7rNC5phatfcHl7SSZEsYJl1Le6O3Mkw77CCzDpoM1s/ubqDZZvtJwg2V73NRYtIR5cNwKlRz2JkeCqS1XnCEqEMBJQNlmbPMpvey2bv9YGmn2/KGXwd3o1246DiO33p77gQJkA8wTalcniQu0vV/7Rc96bTCpxU/fJTyx2Z5bno2+aVm/Z6WrLkfGuD5OuPELY2BhgALtHzr+c5y4kCyy6wagBR7FItBcLBu2LYS9zg8ZhHJnf42YI7hatQBrHr4rOKBBSE1Rm6d2uSQPVuiArXkTgugABKGwAwvddHQO9/B97AM3xqVa/8nXBJ/cXekoeAgPJjR8zcfbXByw2O24fQ1021ZjaGnKdzsDvl/I1tnZ/AO7HbRYYFkzfWokWtCvbWvgivF3BCS+xpxyFlE0+tFqVzzUpuxkV3I3bOUlu0ZNH+3+O+RmJYaCTswpi5GKurtMqFL7TKNfQKCDfQ/+oiN4qUDJR8fKEBQR9xVlVNnAW6+ZQeJPLfyfLfE/kr/J3Zgc/8FgOgsG8YTD/WCPPA+I/mAWmqZYID9BhlpxXQ9+ZyHtHR7WQMvYRtjcTuWtrb05Vx3Gi8ZGm/+hiRE8+xDIpywmmEMJPfKF9aaYFWzZlakOevNwFOm082ZzuzixBOAAsOWSK4UVLWc01Q9iqCs4P5v26PZRCRFQ+pNIXQAXTHPaOWJhlsRi+yCf0obA/yQBuetosSibOFihk+no3hemEmHWYOjOcRBXaZXBoEKXEYdyecS7AaLMw94Wh/JOihZ81Kg/M+ik65re/+78BsBfR8uTdWKrNbx5EGKCtxUsU4ZBZQIfFmUpNfLCED7IcaRGZaNB+iSxU8XXoEwYktS+Xcw/s6XwYaK1vtMfqxJmDuKHixKkaEOADbzf1n9Whcaay1BHFBqONsfCiNoXDBG8zdEQ3HJPa27UkYndqLWaDIwgbzkEOovn8Wjq0xTyynjlnOi3yGH/QcwXxLHArA0riY1uOQs286yoth5UHDlv8xy9+mMft+n3+LrLRsQBdJiDoJ1QDp69w2d/k7cVuPjFhBttufUiig3+L86QJNQXYM5imK2vl607w8byM6UYGJSz09OP+cA5c3txYhAnPZqDSUD6QWyzizXuivkKdQMZkDf90/lC8E/pHj/ZxKutNOe13PcGEGtGuVG97F/iDf0KZSZQZ3chQ7AHhVU5VQHoy1ofU7tabIF6hCwkHaztGwiitCmST5OtledzvsevU4XXr5/MlsxigFEeckKH4biaCmSQHQD9gEnwwTSybYDZ67XbreAjuD4GZteOi+FkC0Qs/TmsP3pewD6K4PW2Ku1BxK2xsBf2jJnhDtjJDnLxsIcvbPZFD1pZH3YFY2bFTiBvw5VV71UOHi0rujR1cZfWMULLxiBaxdVukHQ2lIDlWZ/Zk7lkzomNe9GAW/xtUcsEhpgjdaaPra2g3RxCIKlPuHkxoEFdTpXeKfoKbJIUMy+HWpyC0R0P9YtbSi2ev42B9sOvI9NLZjervugP92zyXJ0XpOL+2GtPvpzNF9AffCBJYvccQ7aetDt7Kp2GKiWfQZAQXNnVG+PXbAda/KJJMsOUw36RCq2M8Yb7mzHmo2qhVsU+wXh/Ae5zk9i/LAtMSVBIai3V84KqOd3K8BVh6N9Q1CQgvlEbVgghZPJ/M0+59DOQqJPGNvsajaF7VYhbxlSeeS2zNanzZ0QpgBI4Y74UMhcmNkzFqA0NzpG6klowjGIUV3jytBpFZ3CmtN8Jz68RpAssewcrDVuGamhyFa1EC+R3/4ePaOGGeTJgoOP8WgkqCqIAfiMN48VOzWVpB5ttNGTJs/oZ0KS5H79jTS1oHM7cuGWPrxFpDCgsf9mjm+i3r2KnwRaGL2CMxNe9QtGAEtzzNSMuqH1UDgCRfngKr9MQphiHhELb/ejIII7gaTTUOUx8O3S/KfiBxWjJU8GGnEUafOj0tMu8gutNd6aKGYlQhf3YmUunfWqg2wgc9pStzGT9mbRwHX9j/T9jAj/rfPDPJbAC7qtKdjzttXXF9PvyvVap9YbL/L7hg68cFyxTic7TgXmINaCDaiT31KudUcSlQ+I+zlLDPkR0S0vzK59lOSYFoQ1FBDnUw1L7a7OQixKYm2wlv/l1rgrokPpcx19rMjJpFMhviKrtuGwn4n6qhLbJaDpXj4jVigpHbNKRkertoQ26NRvQbKo9N5Bv8QZYag7ZPrmzMnd2u/BsPicd38Tw4dS4+JX0+ozzugrtMizLbd98yvZhnn24CDqpI1DYqMuA+bhDjgCt5Miu/qMAKPmGC6KyXBBJf3MUEBL2hmDqkRzfIBY6C4XJbtF4rjUOK7XRJSO+3+MBNqiFA2c6TDaOMG61ZRdtDkqDPCp9zGM8meEMgmj/CKC3Oe4642pWWgYKdyQyeB7ffE2wA7sI/NbKc+2cFPZruvdIGFxEbZmJ690zvL6bvwUOqmBWW0TENoZH23K96S8VjE7BXrXSyC9fav+/DofNnlzzDPSmaZKtfqV2BjK4+1emthVG7ohCJKhqdUl1ln5n/IAUhM6VIiaa1fqID0j80nACYbCZd36k2qRb2A19TtyeC/nH5o0/wqutsThozqAL2+N0oJb1uvnTV16M/gqL71yTOEKDUhMxXwdmoOpqEIR3GlMHV1pvJIm4NzGmtnnTPwtryn583VdPGvMObN2eQ0pQpzQ8uFIXj612yBQGyeYpO+xol4ZVRaWtCCzhKEILroIiJCyv6a3U2qkFptxSTU5r3dCWtXtBc99P6A/d3A39FlG7GQP34KD9XQiDbsd45CiwVYCsyAg0EsG+LJ60j545Tm8QEh6PG4T8Dx7j2b4gGcYWyeOQDKepiZO/1/Fm9M9pHNUfqk3eKQCuv8dLWhvYziTKTlQG7HcvcLVppKRApv8QziGgwwNcw9THwGSMNBycsEEzwQiKffD3vY15ZQ7rYUU2TVWVOuWQ8YJDr7F1P6mPKRgdEulKcK2bLB7RMNagyP7INM0s+wZCtngp8/ObENHIIjJWTGlBYZHxfs7O04fPyrUubDMxEMyN+7ULaVMstY7GBgc1mO4WSq6P+F1LUYAgUcjvB7mSquolipuvY9lQhkdT9hd+AIR4TPy9Q8d/ym/YKGbz6DJ8yzN/gBDSHuijAaAWf/9Q/jVqZraXOLrVsqpzfgRMAny7tfoa8fNBVwP7HVQFqDGUN0M5pKVQGek2o75kaZ76+Q0p8xeLrNy48yVBgPJJy/nrBSawVuEQLy9Z/5On+t5nSQ4n7DlILkGS7dJUCkKGvyl5FbkO1BTno5fk2Mms5p63PgQOhwvFcJNJlfv2/O+NxCWJsWrEuWyM9sXUDFyPwT56KB/KquO5CHh37PYfLCM0Qo6JoMNNtDMMstZG48CT1M2C5zOMeZAyXyo5oCob/r4lJu80+m2ImXJrR6bsHI9OCxNZs114adA+4BV7brMffug6J6GvFFZjtxBXKewBiqzs5z+7rAQFUxeP5iUXDa0KNz2bspfZ1OS8q8jB6HwjZ4oEJ+tELUTh/QnUHp/a8OigCgU4WMoQ8GHk4eQA26D85ybpqAfOF0/5N2TkkWu4ZMwkeOqnMRCZN44MczXeFEIvZEJlkn+7UAqUg9ARgL5n0i+ZnoSErsiXRwWGKqixBurnMxjpTGlf2Pwk1B8F6exgs87SJMAABkPxmhrQNwQl7ysvnZDbJV47rIjGzmN+ns22o5oQfm7DIQXQXBowOwdlgPxQkkmb0XB9dm1DyK6EaHVBvSSs0rrRfBeUg2PlllMxeFBkWy8+yJC1U/SDX74h/6fciz1prrdi8LnUydUUR15ZZCvtt7RVh2lFTe8Icx43zJHmldOhqHkHUv/5/RtKJHF4J2SsvPJHew9FnFt2l+br6Pv8R0tZMzI/w1WO/RX104D2FQsbYB27jlUs+2k+Gf7RlUaK6Yohrso/7vpsygfsyNKSHqC3bDAtQi9jOs9l0Tks3ilw3MYO2OTyinMH6G4Na1aw5kNZfL313QkGG/y18iMY1LK+9ycF/cH3NsTq/yn0i0sjAHgtjV/preEtS1gIuA2M0vce61lawc5uBGfdRbC1JO0q6MN7OK7a4xz4PGAc2uimyFP3mfH9Q24HCDXDpeYKYuiqQ7oF3ViTewPz9Fxo3AR78Ohg6cAGWA/xUcSEK5XNNe7g+uje/fIWT3sV0QWWOWz4tFrqMAVo1jA9qq4DcFYiQr1LkY+HW6rIk7sWUjiRabmrCCh/EGgR66eNw5OT/c4+/PucF5792FfQaQUZm+Iep6bQ4X0sCioOjVp9W18xVQrSdtWJzDD+NwbGONH4CmhwX/SPXJ+C1eODbaAFAfH4Uf1nQdrXlRIK9rE7bX/JnLyQNtC8edaLwa3weMK+ut4SIPA20aaPo/l2LP/xuHniLrimfUARBCM4Wga+G0E6msZUO/tE81F0cM1BOcPqqPSKFIxF5ULwj42xuX2RfBMMGrTp0tNLPzAyP2yXH8ZPpD6e9GzbvDKrjKxeVFlpPCn6wbD/H3LJ7yEEoNXGr8GjmuOMkYmTz5WYeUq9DW2VGJXlpyyXgBnQ0FX10taoQpQ7+3zKkOmXPh/wWl9lSRyskAKXoDvKOVvoXiTYXF16v+V9uYSb+icI7fdQw9Blf5Kmxg3DkqnEMvoTIFdMXFVl2dTrcbiq4+ZxocGAS01no+2S4NKsBJI517XvReXQLgLgDHjfNJMmkHMoEu7v70c0vDv45b8fwJcT4jmSra01KtuCQy96VyAfyOLalBch5rB8UvgfYzClE5S7bqEka0G6tevNL5S57awFdqdT8s/OeFX/bKkNOd833igBNJgN0zudayko0Pcz3IerN4Bvem4MMm0abY4od0ayrKfJrQZKIQ2KY6N+Kq/uFcXs0x9BE8CASJbbjrDzkijiuR9t44EF6At16393NDYj/8VJTNMUimlgISbBV5/k5QrS45Mjd4Nzr2u132c4z/h933TiP8eFTG+5HDBKpueupUnoIcqaGeHZfdaGNBba8XQFl+0q5RwRoHE0QvwUdapbw45LLbO6nuqUTWygLia4OzvZDdMAilGKt0ODP5EqGC0yV+sF25x29a6NJjXTh6/tjTbm4BMR35sFjVOBpmo0UhGxKyQX4nM0k8c/jhKsDoBEZoJ97ykMrMi3/k3nz4safCFk/h6DStAXz57n7IUboh2zi2juGuZsDCdEGKbKsb8ODmnqM+zNv0P1W/BIvjFdmLgOuKkRfIOw9JXWzMZHPv4H9T9DRME/9cxdEKUoAsYbsQzauziGk27rBk8ocT6vLk/djit6sX/PitcvwBDo9XURIJOJo8u32do/Bs2wjOtnQr5gVgcho4g85fz0gscW3yNHMS1dhI35iXYg9eG+TJJYQEtQYJ+cjryIrqld0rg4Wo+iF7S/8q8BW+mcXDBaBJBUlyaoiA3W7umHMmX/ARt0pmBUHSDfb2laLfd++z/vDTNQRj26PKFynhbw5EeKkwizJ6CbYv6cwROS+gJDwjDZ3ph5hzWKegnj0eT5MYFRpuo10SrRGy/PS06n8dXtb5Vn9ZPxRspk5ORC4y7OVmGUHop9aPkiZgH41xDow91JlI7C5gq//zsW1AeaLxD2Us+XK42P0NveaFHOua5gfXj3lMy/2tfZVjaZYWKS/xxp3oppCt65nZSqacx52uGuLiJWcF9y7H/+hrA81TiEr1iZOu3Z3evTVm+syAvAY7hDgMdvGFAdxukQg+jum+hsnh4/Nz2UVHL45snc7CWWpry3usNwwPN/s+OZwAJ24Rdixe8IBF9MGvs2rtyhVcu2KKbNjqA1A2cUatHxUlUkp47FKFZCooFP/g2bpcQlvrCH2mcVSIDWinruMCuZpYgQDaLFam6+d67cqMAb8aAPgJdFnTcg5YNBCAfFLLshi5ZS6lQ+p8+d6GYCnixbONxOwbk+CWsRjagFciXCfXEMaeoNIVN32yl0ogiBgD0dDGz6E8I8I9TS8eVLb+4g0qeBdaO/6rWIWwRpWhFUbb5CmYFPQzpaeLUFzPIxsM+BMsPQVCpGA7uTgEp/3tNtY9qLxqZK6tFjNZFT6UlQK4svI+EuqniR1BgmhNpMMsZ7HNBgbF9b2MxCPTW3vvvTPyRMrRndTJaiZgZeo0c1YWSdc1jy6HL3iM1DuAg2866rcV15LPIYkmXzfaLS+TJkSjXZdCVwj2meSEqCDm1/TQycUnSeusDse2Y1ER9AZ4F7IwqPflowUynWkFY7sXaF5kDnsGCXc/vVMPAEikBi7laEgpSwunVkSrzFvZfA/mjRi8qYm2fCm2h3tlmtiRKfKmv/R9pG2An79IWuD/+ywtNt8DBhj6iAaSa0jsJWi50ZoiYzHoLD6H9cXociXU47DvXi0zG40ZrlzN7Uegg+u+krgf3ASADvA2XQhrpvnSB5fB9CXPoXs80VdOgVK9Nal4LUGthBwGIIWMgPhWZkwGo5sQHFWKsCsmssDxEx2l0AjAyiMwe6KCZjKBpI+YCliYi7GHnfUll6rNSQVxHmdrEYhNSe8KR5HyQFIaS83rYEJ3JQEjmR/jDmlxs17xfgZPMorUZwaBwfJoJhgeJ6P5h/W4ZwqWrzooStVUiTVHs7HAUetpAJ6WeE3grwlRKU3orqRrrhOsPbuIjuo1QV/t1LnXD0wsKs0wdME9BdXIO8BjzmHkxSO/Qu5P6JV5913T1Zm9KTqnMDJ6Hg+hBtaSx0Mo2DyaxrxR3k8lp91ObeqtumJqz8GRauY2adNyM6nYC13zapyFTQTQY113Wu99FaHmHJRLXNEAAwB5OBoVV1B7LjLB6LL9ReKXKaLCGPUOtKVbnCBwwmT1bKRH+y2HvtNLme98y2CMedvDW+xu3K9tbDJsE/UdOER8o6A66Srk3ZkwRYsi85gTR0k9zXmeVRN0mqRCzW/5IjvmG7pKXQhicrFbaPLzuO8bLn86TLrmaaz93EhEBxf9VjDf6yIkxkt41ZncDH1XchjTezTKd/5YTdOfXU3+o3aEFESzkt0yTGGowz+3BdgZpnNua7Im7dWclqo9GJGWY7I4WdiRiQOXteslqDWfhNoAgc3D4EQVknwskEVDqrNCadBzrHCn/pQbivCDlZY7EMROfJ2+EOGDmfOaEwz6jqw4jGUK3tpjmt1QHsU421jAQzop5GiBMoOIlTlN+y45gGy9t1FuPGG6tQsemdy63+/PmvRduM+sVRmmSFRATtW2O77AYqY7mIylMjCAmxviDdn3ijq0C/Vs/x+xpCC/JkyGz4XfDXCNwjARSpT+Xe9EROa2U+2uZYg8CR1YVi10XgIyR2+8IRr6NJltkW6aej2pj7VGseqpvjxK7322sWKxCMNWglTWKzpNPaLegYRZJeuX2MRv7/7ROX/VW/CKMXqrpimPdis608PVPzRb1JxGe5bJfOqvGwO3XDNDaDP4sBGe9TfSrSk42HOkqxTA190gLwDb3Z/DMGYudviINpU+zdPoE3B4anGnCvB4zZWhWJTYVn2S+o+WII8VzEu9O6ohf/qSVn9OPtIFlteQdRKWF/zhv0PBZC8Ue5BuzhPXo5yaoYaYZyPRCW0KM4KVUAXpuK/b2MxUDZyC8pyWrmDYZkf9IHcq+AWDqcl7/hORqurzvLqAmOoNBTnTr8rjLK8L+G8vEgknf0W0T1DSag+yvlqlISwPVPe7CgBfV/A/zfJHiMjPowJevjmxHhmelyGVD1J/BoAGs23a0hLxuMSCZxVjUV/tXDLMlLcoakivo7QmaA8tEqKSHx72e/vjAzpcuHayIQh40tyEoI/6OiSUlPTGXAdYLq3r3pAIDCl/9GISg6VFIBiliqN9hmrneKzOvCFwcF5hdbV1NH67ISb8FVmA043WF6e8hcn2a24Px2sD93sIgKq0JpjPk7UNR1/G8wX50ygnIqXgB0p6NngRSH2X8WTLoVb4ya6kdGnLPZe6cg3H5FhP9a7wnTvFGp482xrdnUU8vSaR4IdfxWFmP5uudwtwXCfeS9HLEZnDGuPSu8chXLK/m+ypMKVvySkvlA/18A1qY1DJHHOpBNLcZIPIhR4Z1uvj6jMR4R8P5O4CPtOQwXrQHAl4JEFAv5kLJtGfru07uj2dP5fuJ/dVX/s54DuEvc0yBKrJyXgV6D6Yn2Sk/CWXUfKsLd008j+XL17hsKo4LBDEBHXEsgkrvMIwvFl1zf7eiaV/kVBZiuTzNNLXL/Hilq+QiP2BJtySgpdGjjW/yWlBGbPGqB7rwU9Zch1gn4ox1IqHNQf2zPeJsjzK9PjbilNavRclgupBl2FVmcLdqqKrNZferaJkFcGM/gfXYjvR/st/IH+XSfPsrlr/nqDqIf/2x0ShVvnpXlThPMuHXyUExkQ9XsiegwpjkU4xVscLmrK0OQGpT0k59VXSKVv0kI78sNapWkHs19Um1c7LxKTCShKr0rexpOJPlqOc52dSeaXzmgsnbFSzsKJlTMo5d5j2db5T+2sJZtOsnzbLOwAqRpgFLNPCN1rSl39LwKwxtKEi4yxOwMGztZ446Zb+y4WVSOnbksf9dTCsxoU35BOAPurVpB9h9xwdIBFq4EUlkZknXBuXdaqvnYd0+EsOUKHQjV9MGPBwPC9OMmOG+VtpyZO8EgXhfFsjwTD4U/uTemckpc/n0+jKT/0OCekK3qB/E1woiY/8gc99O3u+ljFPpgCp/nthTlRi3l6l9m7RHpkSFd3ADUZMTnCN/p2BI+8sJozOyoiL7bt/ssSzb7t8dvr5v/tX1R2qYqxF4m4PAipwGZS7y55//PPiZyH2UWZLSd6JM7llMZ9AAL916sYe3d1eNgemaDcqsWDYvqY68hCrecD6FFIo6ugBaAKwqNdzcmAPqrxTIGKYpv/IERo7kmyWzo5mq2u10ClF0Ckpfm1tq5WwzgcXKeRRGLlqGby1AOQFIpwifoERVkQKeVYxJsKYT0DPWjOnwWzOXdXk1515XISjB1aKggBeIYoRDjcpVl0V7UuwevFgTJgsBK9cRMLWsnigMUg8Wv9RM2zpvc4GjNvBrj0W8TOvhe8uZJ/NjR5u5EkdTOAZDiPerjjIn9afgojUF9mpa8fA1p4mez2QHdn9eGe6jZVqfdui0dcG2EC0Vfr1KB6QssSh+aBwYxrqczkU+jhpcxz8A/ZnkPLOgJ3dybFvG+ryTQc7NV5rpDsmzJUeNedla8/1neebxsUVWDnG6v8A6upz+y8p5GiIoqEhsMsl7wAsjLP8t584n52xAPIMz/v2bg3yAgVbD5PxmPxTUYkRv+4VXZm+WGfsbm1r5dbPxAJGfE7pQdG4XMDd3vHsvVeR4j1b5KPPHVupA5VFoYzBoVYBV5XEMBHTqps++Q/OuOXLEAKwTbNE31Tvo+itPf8RBkvfTcXlvaVfzRF21YY27M6B0MVjBqDPlfInCR+xnZ4bmRQYzBZOmd50AsP5dBM391/dYWST/JHsyzdWCbvDjjAOI0VU24SqY93quf4V21Vdt/fRtkc4wtbwbzocdvhKDlUtzARYYB4u3g8BSylkPaWHxiHWeTStzz/0OSrUBvFTtcKDy0wp/19HEY0w2MR/j2U2AxO0Kvrud659HfOF1Ag2NODj0FYe1yjPcISmL8xhTDqnW62zlEmx3R+Ny2MoR2M+A0jnbbbvS8gh+u8QrcNcvX0kQvA4+dF3OjyyAK/d08IP56xgvE/nOHNkdkqBeKKgjE2gD/GmIn0Ow0IB8MxfiNVP6heXqBMI4dFl8xY/FxxsJmucJm/PM8SNkwpMM2U6l/C+KtOEv6du9dL8Di2KDrca8VR4szB2Ldh71r0NeLlij8LGPYLostXWQymmaHuAg74D84PVovAIhvItZ3Sw0DriJWZqUqTxk0vxWvhTWnpemwPtGYCzq7MgztpvFqmL2pijTRSR05S+gVZDYV7YDG2FA4CGb+9+/ieyMM24zldgh064ZQkNIudCMtf+D6pL3i3JdvFVVwhLT+HcjF3b5RcBLjmCbYLhmGDDsB3noATZcm2ZCvN0h644pQZXHzAhyBLLP5KurT3CKpiUlAO1RoIKDUoKXqAU9Als+aH9QXac/kpyl9NHBAZfCKzqE61LQrQP38rTBK+i9Y1HIGq0fLo7Fjmidn9mZPhuoyXkq96j3nTZOeAhZ14392bkle+Kq9HhE1h4NWKk5AL/7C2Bl2M7Pq1JnWzAncNjrgV0aY1CQdPyMXAz3rmWrWGDuuq0HTWNauYtGmGS0uQ6ZakoRMD5xds21E3nqXX3nyvrlm12TkPrZr15x+RWwC5l9LSM3rAX7DsfaUCeSinH2lIJhyvugfiIJh+pA4bHeUARVAKaHGjorY+bKRIBuWSAsKt8NpRhdvfY1WwnHZ0GFKUz8EX4IqMRj8kTGwfyxSfx9rF0HnLP+StdCgc+pvMBEeYT1RzK8bluZZdOscOlph8EYeCnFQPkBUS0K6bQGNDrHiLpSfBECq5R+tQCsfZYPfZxUk6TyJnMqJMfMpkYzZEvsG4hUrPzX6KKxmDaApHcNOGNTiIVdoVsHhU5DTopN7Tt2ynix5hngg2ploCnJzazOaoeWPuKW0p1KAwkdA8dVA2MqmlU8bhN5kevqB+/bun6PMnK5Z9cJoxwIXQzNJvZEFU9wE1sNdNsmSt6x76QJuC5pZ251cZRqa7UTWQH78JqMsIvYu5u5+8/iImtBjZ5mbet29uLaoFUF5vvZmRyozniBx+/XJz4+cMyYzZMJyZwFss8bzt+YDjBOkjiuyfo776Vo1tAGzbZN/LU5T6WYcFogHeLuP4xlzxoCcmT8yboZSP4G6hH3HAYl+ui3lOn1AJDsARHp5ktSJUik3NwZ9CCyaK81u9HRvajmQADM1vJb2RRZ+sruJvI94RfFVnTHBkAusYshUf30w9vgwBh9pGR7EoK5DwGH17VS34xCn+Y5W9tYcJDpbLXoYjRIDTQYfMxbb0b3XvdmrgN9Lc38c2V5rDuJzdrIglD8Ttgm1CFeStDJkg+47VDkMp1BzCirwuk0IzQnZZnvey3OUVStxghhF7RgS641bY75m5tkuFr0eVNfFrJVzBfjhBP5tqvDT3PmqONnp9ra2toYNif/p9tQvryRUK8mBgB7HlwkUv82MJV4s2KgmBdubaqpE2PwTg9M9/E5nAMM0KXplYlXnT0k16AT61Xs1J7PHde11ZD/o3kT8gM3RWkZVQdpKjtOc8gglLi0YxtQc7GAALiE39oPVvZ0zaHNpT3OB4u0y1DRvhCrgotgLqICsckv4sqokPf8oJ/w1IM92qCS5oDG9es8b00Pq+A5Yb9uOise0W5BFJl9ZkRUuVOfoEZegD4VWQRZcVFkm5N/t//MCPOHprtagts2ij/pnpsKBfusDMCTk5u+EWzC1zYemdKXI3VM9vPKJXj8bDYicJAHH5e3YeM/z4grJgzFxDqhBEDmYeT2qJ+0juxJOaaXyJewhHQF7yHG2XuAPcDJZc/mJRma/sCDcDagPKaQfQGrKNd1NmFrN98bdEHB7YSaPQTnrpL3j4DbZvB9ignZjo+MVKZn3UQc1G1QiRx0Nh6eamOCO3eleY8rnKNqP8kjs83tvkF3YwRVstzVxZjl4SN/Tr+OgdkzrEzt9EG2tg+9zVsJtucO9jir09s9UOcjtIurAQ/T9HqgmoI/t6Fkce4mEY7Wfms5LsrtURBHE8W9W93Q6wdnZHiDMkuKM8PzbRMyEqjRh4shnp21wWHK2JWZf4doIdmRkLZ/QtkpbbyaoERbjKTrJLLJwVopyFkTKYUGLlxLyvMmuoiWU+8IBTwSbjK9aM89Ez8NwmciFlZAazA6dMaYNwY+8OUwsBNZ1wJJPbTs3ALIVrjZwXGSdwmEqP9EPiPLmyCOEqjIkeO1l1VV2Y2j7DHqHtRwu0cviANEYWL+P/3pd3IRoH2/uApP0LTMvm2o/oRoUq49ZK3Xc1z30yLtEcHpZuSIoksy/sWqGe3Eba1XWufWc2qh1WtLuYpnYOutHrTAngtSYsr+9MmnMUpd24bjmGG3FSGpYCItNp8LqJc9v7KoCrBYLa9yCHt95XHs18ckilT/D44GANHiyLZqtDo1x6yTKcs0qw6FFPz91FFFc5JUfJI/MoKO7AdLdZj1ICY4aXkZym7+GC7tZzXYO2vgmUrqQbxk8fo0qsCVqZp/eQfvNWDL8g0sZF48JLexGkHTBsYGjzgBmVlOUcc2yyPy7DAWr/sV7OI1Ja5v+ILGlBiXUz14+8EfpqDVHOi0XBS+Re+wm7YyD1yOlUMTHW20pdqeb1/3GkqIt5zV/FYthEqVb1dhJJncnQoob38yQQGW/8GkV7KXiG4f+U0JPXxG926MYNm+jt9SguQhxqo1ep2fhT5mn9erZ/MW+HXzGwnRU8vz66ksWDyLcxPRb8c1U4zAatVL3orthQ4t8wpK5sF0sx7PdJIrf+ajepylVmLQtVl3RS1exFaSAWO9K99P9XaQIil3tD/YDbGDuCRWPoQBSJnvnKMhzN0BZJdRqPJyS3eb1e6xp22OY90bfffZIRCavSqVrjtgWakTtqmWvPi5SP1t8g5dd/a17TKCAa+h6O+dwc7B6KoWtviS27sg1E0hu8Ek+iVLw1SNVLm7nVnYsEnCjv+Ns3Hs02WrJcS6hN6EM685B0NLr2GAZEVlzL6uFM8EA537wdcfYkNIHsNE9MNNU820PCYnWz2kxPRvKzXnX6M0/yZ6xlNdYlyHyOvclngeX61j6MDvDA7lh0UH0bVouzsGUlnfSR8fabZtxwWWDQAz1hdmK8ejYnMV4Gz9Ny92BZsIcGSENjWZN1ZZgoSQIr5CwMXNYfLWmdxQxJkxoErNaXjLGDS8ozVpl/y4zdO8nFFuiUh/6KUM3AC4uFtNXZoG+CjvdfvxDhL6Hem5pjzi1UAAiVlwiw0tToRAi3CHCgd/6ajbpZ5+SvJWAYd4KQnbW1zINCCuYTrQnfAT9HGOW+rQKseti3RDKax74qEJIvfIwk2OX3LF5AN2duaA+Rbkywtqf4J95QPWjPVbTpdkiaR89JcI58UGjpazKx4uKdlWVYeGpK1S2SQy3ROpYjSjeFVZzLY6T6dRzyuHfVbatZevu49wE3ReUv66czf+QXzx/FW7N1ZyE43G5Rf/XQApwbd1yXfAVJB3wUnjaySHznnc9bgcFyxH8MgtuWpISihNdk1Ar/3ct0qcOztN1OTp29rMwf4E0xJ1i1yE9SjNsrTt1b6lBWeWYt1mLXxPqSIORbfZ4VfD6HCMDu4qmn84gXB1GBcPafB07mygiZ1ajaDB4kvMOUCjs3PdMhulW9NmOBjwbb9/uSQD3Autqzzx2/LANDmIXsOCvXqr7KAl3TSQg8AGPo3edt1GUBAwHo5Ji7AvcmzQJLfpCI79sbM8ALz3IXFa1515HglAXSyAqsrVhts+NHKVbN2jRDcIKBjYlFNVOTIcmmxhRPpRK4Mc4p0kryOL8hhU7N2W9jjUseO/IQjlcOrzCLg/lztUpYhxdhrBaXBaf95+xDP9+yV7BYIZK05buYm3m1ND1JjLlfbOcHbE3InJzQD4+bqnO+EDHiE16aFZ5oxrwttnDbYZyWkv2BhUH3KlUBvA0zmKwDo8QA52FVnJFopn1YTFWtwFXX33qhhMIfJG6TjLhd8+rdTLuQK2zN+iaXI2MzpqFUmTbph2Etiwq1YQSRPXzSodRjxmBH1IVKeBUz2fyBHGc4UFoC1JV5XJzWUb8ISo/D9l2TqLvNVpuR7iJDtNu1hNMXt1UaOmb7V3w482Yx0EqHPGYJHF5hiBW9YiC8L9XPeBO+UmTkBUJEqyc+d1TAogY527OfO2YnIXXe5KVZwObqRy16IqXj6KMsI//6EoHMEBJ2FYiYtHTi3pA6YMq5Jv8bRFCS6uA68Wy89/igI6IZ/50N2BENmvYyK83/CbToSP/n/AP+BdIyJmBVJkzRAc+i25nv6Qqr76dhDshWLiWqvK9rVbL+gN9RNQNlPkpLDpkShiKXBBMCwf6HNs8zswTiTY3cW+wxg8ef2TGLhrNTzDeEuJXLlmKqjaFeAdIWU+h0z6TR5uHaMAV0OnCLLmsCmhDV/S0LiqIioplMUEOl6+z6FwA5JCO7cl4AE6Jf4jz6h4W7L3QbcVlR+ZJF99CjJ55/1km0RT6Wxxw/ya3iTpoC/3PNX4/qYNcohybN3dMSOiilQorX96Pxwaiduln3n4JRPv0CZRxUoNmqchenTveehOyS/Y3E4b8SYGGHdZ1DvjvOHaw55RQo2JdvJ/uq9q+uBY7NpilmPbJgDxJkzSXP7w4wNE0fxBSTQN2iTRqSNz+RfAJRW2OnSkDFsWjcoxnU8mCzIBvEIJDf73427A0EhXKlCtWZx0tFhT92pobY/IsrTCJu8e3pM6zbq3XtHABTHooZKAI7tOg7LhTe7fP/ntamlzEOhPpaNIXRFL1Cb1iZM7ZQbugD6mCriELWP7Hjofx9p6IwsRQQT5LaIe2sDFi7+kbSu+NsJeet+nP/H0QKxBAaQwa/vnRGJL8GzzqgLgNB3+zlGsqOR0fxZWiWw6yOZ92eybKz5ouzmW5gIzg0U/serYPZWcIFx1xmHXo6HxzLMQGpcnGzHNhzUV46QIJsvrqpMgiU/34GUjMDPQkdJ0vNDblzFxj8aWMIm0gwnRq7nTFyt8NPp+xrXjAf9b+Y03L/PTvyksmK/G/Dx/Gezp9XdNJBXSXIeexwyl9Zmm6ZEJ8dk68tvfSJxBmLqrC4dR//jwLldggpn2qBHDrjkQRqQ71urqwfnv9wmW6pQce0jzRGvyxwlJDQ/nj1Y1ntzElKG7cRmqp/ILqb/GRIHceOsxU+25uc9+fcvBgdcDNd/c3MmXZ/hao672uV+PJmPw3VDX+lh0+/ZYSJH9ND9vmZ9y4Tu4Dd7GQGccdvlLJEZsavwNz5s0vWpyL5EJ2HgadPbZuGs9OnhVa9wmgUPXAypn136ovTxbRdZGKhvzuyqHRVzxVD3zxqFTYlNXxffSD49yxjXKiCdOEEPQtBLbafyPYbbcT9fnA0KLDHoU60yxDAKqElGMPaZ+GyMpT7FZO3EcgXHTx5/sjCU91hNOZVZofgG8bIlOQN5e5qgt1pW/sJ9Ef4+I47EfIoTdcdtK2n8NYIyMQ2zQdDD7bchXwHuozvNtq6jcctzIQzdCBKQ63GqdxbkX0U4KhiPsQqWLCO32ijMXbTOyrhWi6JqiMgnAeFu7sA3oYRMtfU5wyOp2mRqeuC24sL9n00lP9IYo5tHX1rfSnOKRnG2WzTZaHH9k7TWfr5JXekSDNLIVE4noPTQDQOSC7DGBMQ+z+LSe4GUZQlgW1lz01vyTvYup6mSSwVjk1fUlgIKyynhCJBlU2vsx23b7KCTt282AjqCXlOiUgkK3Q7k+e82HNzWOu5Sn8dJBjBEp+oFpfVFBydZ8S3S5Xn36BTaVTkJ9IotG4Pk7mtyyHHZxSLqKZBQKTe4mfXHd+8CooJROmDMEDxJIHCqJ2ru7iVHumVjboLDJrL0gz93rKbeAlDfyEMwDDIm/boxGrGoBUQGZp0CpbfscDgWjcz7zJiND/zaHLXjE6/vHxLKX1Jeh0i+3FVj1XjDBLkWJHOxXnGHkdeCGwTpp5Yn3/Lt/ppqq577hlNVFk9rOBh2SoeY3IvFUbJecoid/USY0nC0AjTQen5GQ2BsWzmsBLyVIqEY59EpkXpKg7fn8kO4or/NkR1HM27DaDnZE6CHzvyk5/x6l+LjY3MUrg0BtrvbxQ1ApL+T94v2IuUlg5IV/oeUHgiA87fFJ1Afbz8A9KvZCO7UA2yBm29jL6TgCFtHLY6th3KTqnLlC3cx5pdqxKxbG9f75Xr/6VrNmE0vhQXRCfSyxTDx8O4QQNivvYjG2bOKz4IefEyMqnMjFTgF2Js1PYQ0Rgy0M1MkW7xTvQSH6LB4o85DyX9kW+TL0r+WTlwQbpzYzegLY1q0TQZEEWMLSUyrFfYf/Apy0RP9Ht/wputxeCe1f0tZrH2kDhbMkvK6YtocXk4xM8pkWJUE9/DmwTYGwkWq843Oqb8TB3YKx2jfZQBl2OF2fYibDQc2nAe2UoFdSnVMUGubszP39GujCGpq6eWC5OkXeUVrmy68xkUcqH9SkGTdyGy9vOjH06DH8TskuDTWtchBQDKzY54uoRrgOC+64gfAJdQcAnhvvcAODdBwlUFvh4qyRiOEW52k3DmOhquO46KFvvwLGFFnJ1Jtc0C80VqWVELVTltkyN37qFqZZofreMdJsi6/VgPxIm+MuLzm1dbz60VazoQTrxuL7OWtavCn7FMFvMYy0d7IED7rWZHSVQEAcjlygVShNKH7FjmeYxJRfgHZpw13cPq2jZl/DqIA2ZItGgrlsiDQbqBqHHKSfK2veLBJreDTQqaJbenLjHj8xdkwBiL+zyjBy0JAUruQZBJeCK8MQjUlILixQIKOGGk5EyP9Iba95T9pF2TMqFRdgYrzyQaZlJ3Oea2Jwoh1YVcX01xo/6EEICVChm63zM//RURDTIlBF5UF8ovIwuIVGxHxir1qmVkd1EBtax3GMxHuezer/o+OLmoBmiqEqlFg4IcD09I1QXZyCcp9/AXrvbyJrz1Gj9qIAc2jqs2HsOhZ6Yqaj3dholcgjzzzR0nokVk3Jc5GbLm6Ru7CnBgRMa7Xlgu1HlsdZ1v8i0IBRFxTtaKPzX0Jn1SX+PjF7EP96eLssqYIArBKECBbNgH8cv3E1+JL9Obful689gnxVu+S0G2nTAEfmu/+tqFFPa4/XMqgaEpu3RfHFfpweKs4tNM80ZXanM5pCIzjVEVbxIwtzOvZhT0Ba6EKZLsX123qCWltMh1z+S6WebMnCzD1FE0CM3jO6j9HLN314vKwBXEFyOuNG88YWM0hKQ8gtMKg6pKuikFz7BxZRgjI+/A0EN+AW/Ut9npZqcB1Nfsvriz3T2BtQZ6/zFe65W3IAclddGto6hl/olYNsLk7n4MXdN+hQmEJfQXiKUuRstU0CIlggjxrLu9z7msbZMGb3hUoALyHz9fOmjU21Hq0XLiLT6y1tl7A9O91DkAlPmQqAmN6fx06fElqvfaH5cX8guT4sRIyeYbFbRtdFrU5EIu3NekoVx7m1aihwfcP2cuYpG2IEOrmX7btzqgnRd6b/D++dyUtdjR3RXP2UfhGnfyGgw8S+TclflEjF3suAwZ2Dff97AMSijAk3GEo805PmObEApEfFI70IL6Nb/E+VHQCw2QdiwT5it8WxoNe0vEYdug77aFwTKUlybi27DktCk/liHtZiw7PNb9olMgG347yMoccgdgmqziXLSLFPcqRN8ErrUje7Sh6E5cIoSHgnSsC8ysWZ38/4zjTq/rX4KgmyThECKh5PfRhLI48QVVlXCXspkQXgnvcY17GrULXvqpno2taQ2juZE/A37UKyedQMflHxDnk46TydsiSekSC75G+t8ng/pOmYlLZEHMijAJthE2ufugfJlRJ2r59dQFnwr9hTkFTZjHen8BbMqErstqOyUAA+Z7uTgk3zroOZs5Ua3NJzV8WSjQMh9vSqtxDonnadtkTQT7Lygbg+2kZFOUVPQ18ZF1obgaOTXsmcrs4/XpE9d4VojH6RpIyfGBz49IykNilaMzpUq+rIsZncL6ASIGemCbwcsqheHsL3EHGY+dtqjNLNyRsSeIVGYSlzCGr1e9Ud5nD8QqmcSZMJc/bcYL7aulTSi96Gvf/54pDsCknAXVz/lPjeEycNhWddItY6gHu0cKDiF6VxBirFLUJzS+8ZpUZLWWtYgOaf3tpQJY1+2un3kH5b6pt8mobVyOXWJqEbMT4fwXsbAfaowgxHXRanhsdUooxAPInBUyRuJ5UluCJjpTG7HyiKTA1LfTXhMidbvx1QA3lJdNISg+gaVy78hAvv3TsQpzMhHYo59NXN/r9/ei+KlYrFcwA+OPE/H/6yTqiGv3iOrtgW5+ycONsaAF5uLzIfVG9qbYm/tOd3MFAT/K88aEviV2/ZQrae96yV9ZE9n4JAIkpVK6KgjotJrLSegI6CSTWl9EIOF1vnzrspPgOc0cW7A/8xaYnYwsI8olgASb3J4CvQHCVIonYnNBdF7PqhXLvHZyTKIgRV2LaomRW8xivZzmgtp/da+dU4765Th5hxNxG6QIG0m7wJi3yy6rjUlgFmju4ktw2SxooGQDfKFC5Bt3mWgrPUbKAcGFq/X4MjvaTLhgLeLyoDNp1S9UYD5uhnfvoUKy64rFVyS/ZK+ZhO2Nqvcfvz4V11b4l0QHqkO2bktNLMqlm+7VLBj6lV7IM7MuINqwVVLuz04UIva/9LWGBQ60Q/qCPfwmH69EiN+42A8niDTIwH5HHL98a1pAyaqdyrboIlS4bwF4pdFlmdgkZiOlRSi4HRPCrdHJZyddQp+Cb4dYWn3N+EzyW6y7j/cwqw+r4+9ICUSb2q/pgih1mtzg+SeJZeLkG5XEtGihh/BVeJ3dY8kK5Ei7fsalgspT1tHT5q5EjaajxSrcwqOi8g/+G+IBK7cQq8eoiBIN9nDcSrrhWbeiEA8iOOZcogSb883STTcHcOuN7ZowvpPGsrULzJ+Ky2on0HGQA4/H/H1/Q+f8pHefnBDWAkbbXDAaMxkMbNa7JF8O3SrcJSl/2PkqrT6vNKCiUHSycAnEKc1vD/RjfPMb/Q/H4MrUi9XRUsJQCIL8K7ScXemr342qQp8RGKaUHMqDuqWi6GvUyFWU8dTTjGgkbsaZQk32mWynFOZMy1txmaY03eAGufSRipaDxxuAUKWkusItueFuDa3sIkZ2CTmkrV1706/gNNwZtmrNUmr3009asckBYOiv1j1Pr3E+gYhG/EHi/Cqcb7RhBj/54RTCQGR/DLXUPhAQbqTPzFxofuNjHj1Tx59cIaftkDevb+Ag9wRmrrKxJi64/NLifEK802Q3BHtG/HuUs+9QhkqZAZ1F11bUcqLq5Abyr05oExb5xeRnWSam022m7SOZqccgoDkQtPHmikaMaHE9khG2o950gtaAs5eeKWWJTe0gZUx2j4kBwCYytWknxi4l6fu7UZ2WiXWXpA1k6taCPJ/Rwfingldww0ak0IOUnt+b/mesFJwtw4Bg4W4VhyAFf93F8DNRdIfph1aL/dYb51BI4l68V7YhC9Jyo+XrqosCcJOKB445pxJh2M7E+FAcwyvdhgHMPJaZWs0ENAcEVb2NQiGiuekW3fwy3bADjPVnzvRmn6Lfi6B7omErDkzPEq6e6sik50wu8306CrrchVBw9Z3EC7YWZfvZOKkupAetXeJNP1ZLwYNh2IYo5vzgtBYoN2SWv22vK0aR7Ob0h0p0SjL7cYBdux+nJz+YRygrMqQAa7HXeclvPD4LVDl85sWRM7w4NglxxXbbDODvyv9JAIyNwS7lELBfsOEES6vWTV7rBxiPFbKgcg/5kRveBkHFnh0Oq/uMjNPEug+9D9RDqzS7Lf10J2C8ZzCtXiV/4Ig2YLp8SWLTU1tAdplcloPHvwnvyePiPm1Zi49RKIeHbL22kyooOL2rcGmDsXngS9T00LXVrdMZyaVbNC5URm8DC4sUoqhFuIcMSvWO+YIUmSIIAWI4rRfw6KKpbkb1mT7nVYk8sWZkX8t3cPNT8c54EOFlL22RYMhC8UT0t9p4EbhTSz8v+eH05efXelkQ6Hm/d4RVlf7zl0+jNiXSw1np8OFFuy+HE4kmoxfsxNMEUHAaVyfz21yOshjYhvYT0iS3xknSTpjMgTcqXy/w/Qfdc5vb+4Oe70fmfv+CoP8OsAS0OzxE8Q3+mYYNRi5MiNv8V9L+j1OUGzC5wqx9YRWOnVD1gge93ht4VydcONMWDlUkgnMFtVXWMXts5aBC719LsGgU0t0qI5ElKLLlX7iXrV69xhkr69l7AncoXF8Fbm493Fu8FjlYo7p2IcJgD5JT9cVxLeOHGXBDQRO3lyJjxR15bSrNQ4nAm96GilMX2yvwUtR1bMprZOiKZdawtOQ9h7skRtB/NLlleG0k2RD1UFTxrsA3SK+I+oKPNOQ0u3qYCdL4mq+zSNJy84sVoYd+3Hk138XBRETIoiRnrr4/+JZ8H9BFrpTA6J3GzKPkCAU/MZw/82NVwi+QJU8QrIBQx8Gr2Ew0dv5/kxRDdiPV17Y+bokmu4zXnVut5FkP9GF4NwiWieWT6JmmNaWWBkojzsdPIcYCAnmHwxjg7rK9+YP585bFCVIwJMCvHhwMiwfhI9lSaRt6qZtac5zT8TumtiljvXpAasChEw1dtBjsk72IofI0JP4Pvk5iMVIj5O4eC7bya/mtm49A0AJuY8Wmd6z40YRYYhDFlgsEPIoTcAQQf0AhluVe82p/+h8lahhxv2Jiq3i9XHh8Q26LLWOD9FkPj3l/0jwYXRit3aS5knFz4udOaC0YugDr6gPL8OYzw7d6KtBIPtUi90wxC07lV/X0QsrkZqY50tWMlrz6b4niWP7t5mZkPDEjChYhJ9mKbRb2Sbf2HYPv4C1caxT4Fr/B4/G1JIZ0nZxi382u64cwZEQv4GvMfbbAvnN1FpoT0zVe55P5PyfCGE+zkrvHklxXBXODv9T2zJbT3dRtIU94175HqNv4D36dFUmOa0UY30GtOBIonZtbaliC6xiqrlidgX2siezcD2PvMzriatRKB+zkRyPsbeKvuM9bzRWnWrlk8mVMWvBpNxKCQX57lM+ElQXrIwLyr22CiR/BUbqbn4CO9H3mOgVplihTo3U3DM/JEluDV8eNff7tpw07yjqWhdRppcM+HjPt+Ti2pzc/QuegFgJPyD93SOrYh5QmVqpX/wm6K40muKY++J6g6TEs3yBksJzQRO/ECtw3OPL6+Br1gXbvvXvM/BjSB0JV10TpOfGAUztl4Ryw937BByghJ4CUr873HFPgDJQIZdzkw2W4rUGRe0e/j4xbjdoRQCaFe1y1p8Am09Q0NmeAVf81u6DR2KYWy9k8hG+5KYgDw8YZejPlF8oFkpCczN+PYzOQn3I5FO3+G7ML0IaCD6ZKpfkHHcp/IxwGpwp5McKHkrrfR0s2w0+sjqH8BF+PlxZ8GDVpPkdVab4SwKCdqAe5LNd3pq6VdYow/TeiEvY/C/5RxiF4QvekrcnNsN3atiKpZH2tMKeGa0LnNK5h/f3PusvLux8yV6/WY5A6JGVD5vjpkwEOOPBe9t2pdpch1pbYuYdCn1bxnjxwjaEYeK3/ERW8voBOln73zOxu3zEMTGEKQF1ufV6oS5msKbGXJW/9cGTbqXRVss6nAwhZR9Jes+Ac6fPdcmkoSxtN/7zjkEbs72ekFbqjr3vc+Wx4nu+ZmX40ocrhso9BbEiDHQLl7zDG3bk4l6tktP0vhJDyhbVOEDDKfueJqp5PHELiemVMbt1AGIC2O/FHMm533fwALQf+L3pd+RwX9RMnPc6p/yZq+GbRVEQNJlwkzkdp1XeHkosjeCfLgMspTr06/iA3MP4xbq6Fp0tk7ovLtPNt1LTckSjOvKE/T9Y8Ql8kvVnDW4oNGsImPBNu5yaHgZ5gA47vVzO595HY28ZqtzTq7ge7wn1Awok6rnKWWKZa82qhTGYQ3E0b6f1yG5HU/31oEOjw6H/zrokscXNlaEOs1bsWVqWEEhfNXW1WE3DaQCMrz77dlBbuyCFPUiuKcJcBG/4uLdfRGOhPRza8anVtIRK3Hv7a048gN21HHf8VBwE9eYY5nXeXntZR+4XHa1QFfcimvMob202uRGaWNBK5b6zSeXlqu9oqK9bDwK9+/GzzN759k4PvPRN5JMfyOF2nvFgwNY+B8otNCfEGZ8WIRAS9pGofcdCoJZDBTO0NZxTKqO80B5ezW9HKSUK/PxbjktOHWs+KIYECZcEc4USQOac3XGToUymatNFJP1y/8NBzMcZ5jvzde+gfDA6onsuwfsheP95sXIjvkvw/kxowy51nzrtQ9hnooUkdQo5W1kcAt9ErPYXF+PHwDkkPzQyigB28RsqRowkq+k0XuMr7fRrmMw+WUZaWOoaZ/bOetDxMcKoarFga7NHIa4u/YVm4lSISr7PW3SU2hI7nlzsiB6tybmt0ZYh5wXpZMOhBEj4tL2i1thriPURKV/E9OGdrnIwTT/c3OsQ0sHAJIscaCgya3z1RipY8l/4IH5EJm/yyeS4QHcAENPEF/HnXsWZ2srXfQUVxEDYO/wlk5Ju1oNNVcGUDgzasxSRxgagWXOpFnTRrAk4nycrq1mfeX0+1+8+zzEzJSqIuEELRuVJjU0wKoS5moSAkgoURxdVvBzA5EjgHpnSWItHg+kBH0dCSy4X9Yl96Pbg3yx8+n/t97aoUpx76P1nubIpYEbvGTh/0Dop39nrMmskYg4jkjVoFMGemmfie2KpzI3SF5Qz5TUvhMQNCHK+AFfJDRkF2WNfC5bYEAPP54+0HzazlnA0HJ5pE16UYLDw3lgFshv5k9khDYjvIgF/TPq5FQCsB9JeWM8wyPFYep9EFAglRJD4cXvrIVMzIpMgwtJi2ybRgwKAHBzzzkPvafFklTeqHdcaaZ8KOPer4+Vz8MAz25Ofu060YgfrTANF+qMztU1Q2tvkjY99wEsuomFTvOyiXJNxIkC5D3Y0x4uvkqYL+p4khEurXsIPds8/1XrYfQQB28LB/18mKMyv/AWB1tE6Ckovs8H1H6BaSQS8kJfyVAswT7eB8WU8hUJ4WvLiAKte6iTKGKzzP5X8MTGnB18gifRCGwWKYRO+y/2+akHDiq9DEhcV2GFMNWEZzVl7fsJWsIAqBQ3WYEYvictItJFFYok2vF8QqqWgH8naiZr+Fy69azQf1p/FbIkv12t6IbaYJoJtt/mERsPqKqFG4jaut4MQcqqJV4jdIAKhb5xqtxY1XdIGJHyAzdjPgor9HI1YO0WuY/4kbWdEgjb9AV1vTwdQlA0tvETIYJGh+wCR1AtSR7g4JsjS+pcp83SqSHiXyhLKcKpTqrNeLXc3ytKR46fEhMFZeu8+8CQEAZLgXWv6O/uOOsa4zg3zwSLs8Tr3bb2zuDPvHGlYcjmYk8s6kdNSC/4Ld4cdiZYdx2RV987pBeEhXRyayy7NjQnIXZLXWTDJ6dr+hJYUIYhR9zVc+JF5Z/XCrOophBrxamVW4HpyuZ9g3/R5UksEJYnHixmUF0d455fYFpDMNctXtpY8dBIhptsws7cCDnobtGvuTsOkTelRVSenWZiW8dbHqIbBVIpKI3z0xrnwajbIzgEJE/k77W1GWAa6Y9NChhorfXhbSbIdDc8eG5iSwHY7T8xAydWL7kUUu0D3FCQK1/YeRIbR/mUk8SJ05bgD3CBeYUeUODrHBiiF8yyA4mtSwWj3obtrNlBz9k5RtaEGZYQ+05y0Q6XgFfkYfk2ItYTIEt7RJu5MBZPZ+D49jg7cLo/wKeYnN33DUGR7AERt7ITCqsyOcMtoF6F2l+0PIRpr42xuI+lmFa2EkcPKukbMsbYUFBqLDaPFk7XKQFL2TOVANLp0eTMagm+KF5B9Q5roQm2lS34O5U82+FtgFN8AdVEvvK91pqusZ3FL9FJMHr+hC9SiMroRk18kGeN05Qnwucz9KVAPcgD2LBahhWqrjwkt00QTMOAZEOed0rMch1Qe9Y/QNBoE6Ah/CPUacUyydmFkrQoyycoAeAutzL6Uwq5UV+WShvoxpoNvm6ekw69Y7kV7YSDS12hKOnC1uLb05u2XUIVPFYRDQXZqfH7pc7evj5xxHwxw+MzubZpvwZeiW+A+tZQjJxiHbVMAIPmJVL/8VBhqneks8tW4MO1roA8Mt1DDLNbwvW84pdq/dbS8vYdI3hTkXRDeOnDG6/pY8jK5FFB/9syoCreNlNWkDMMWQ3/lQPx2HOG11xgagad23oc3E4o0xFV706QfpFeAHQoqhDIPMV1Q8Fb3mwOkCCB+WaW6lZIXVoIKpITzz7sd03Wuxka3EIxUw/1BMZbusqjQvr9zztGhXNs2uangkgh1+FXLSIW2XLh7//U+fyOKyPK7L9B1/0bWYmPMKFi/ROagG2+enGbQfUnVTh6XTVUCsNV92rs9Sk6/usZ8Edg9+6wwxjSdtz+6eMTKKKjibbAN7NHw6oXCeDfZz7i2q3//v5NtPOC8gILH8PlLxcYmjJoXZGX3RW/h/nnh68lpZnvPiJ7h6MRdgYr7JqG7utLd8muRT5DSGRM8yYLpOKeBqIA0a7I/BV/PZdKhBQxyyHdXfHHaejtmtah+z9ZZyDqZTdugyKcG4SXVSxHIvZhfKowjyCHcZCdz/RaOnRxuzrXdclqe+vZwpNLEgbr/+kaDLLrFVkG4vQv0ZqSWhW9zdmzEUns09tfNQK3kjkLclhNpBTOYtmNHDH4wiIyettlJI29XTndcpED3eQ9zZcM1/xE6nwJH4M2dt9TgDuwzEYP1BnrDTfMomCrdNABHhQ1t5K+mKr3WbC5MH87k/jy7aMnFLOx0lAgTqApz00IQKUO5r6DfaVfOU9rzfsd7RSr+1SctvDxPcpptHJY7DtHlkZxztHvWhN47xG6bf0P/+Mr/hrwH0jSxvAkZhXPRQB+sU/7hePfGUSlepMzX7qQjxS3LmOem8VOv1sTXWFJf1Zj0J/3sdZRiiNJUOOlkRJPRy8hDp9Y+eimqIHzjSDygBZ3AN76A7oobEmYq3Dnbx5sQ5A0zr223Z/WtuGc6lMtfXoWAnLBK0v2tBcOI/ZpZEgldN0+vYeeW24Ncg+ZFQOxsCbqqLYeGYAbn2Nz/eEqnFLXF0ZLJ/gwlSM/HfdPfWYj+BkgzaBwPjjekpJEP2YN8nT/zW4By9tstFoDApSfAawszp4phSNVobYk/RSCBTZ2kd8eDDObGkXuMdReanJNpRXvT4Qm0gAVLZgvNtKXTIL5cwJOSnux6ZsaCEG0HWgjRKa5T/b6M9LtXNyT0tpmHdSLV7IWkoq7UScyQ/6VdBXdSzupIhlwnFpIlmBHMJ9ueJLvzXzB+9H1KXqYJjzGIhO09uF7CsXZwqsTcE/oUyWOuqvBovU2KR9IJYC7PJXY4P2iXuDZHWMro6coTiacNEYxkd6akXjijuqspNC6494oVPGglLLmOnOWXHHeFEUMMRDS9IP2OsWqHbwK4ht+otA+EYCyID34V3pLuwhNuwwFQPu5NEUJo7eFoVHO2CC2xMU3/JUWbG5gYiGMMNS+hB6Ur7JI/V6DZgCPz/RbptTrTCR0iDlZ68tv7/c6cT8I92SaMoe+PeMYmzWqeUvX5RcGuTdH0r3BcG1zNuL1et8vEISqAlTySYV8tpkNQ8sb9DcGEH5xKP+h/0htR2Rdy5e2Vt9HKJQuIbybHNpw/hW0bM10C/j63rz0C2BhFSzfflneFegYugQLMP8hUZQ9g2hvpvOk+cOyv9KUq0mnq794me/kVtU2oQOoTmhoOPn9PDaUqsolVniuEBoiNqKZl+bY1pX1uZMWuBUegGGc4Pf20SY0JT0WpatgZTTsyIdeK5IpKJQGnU16VaIRRo5C6YOSejt2GCCrZaJF69+SkRZ9M7YcUww6iOK77uBXumaTA/Jui/zDtZ6TPtpAb8tN59em/TxBAtCZR1pz+9NW+NFuEs4NRkj1NXaI9hD1dK97gc63evwpco2D5GfQfP4xmfjG3luMYkk1cV7C/9UWXpUtZ1t3rY2XHzY2L1zP54aJR3i+Mzkt3mjpu4P4jrn5pWP8rzYSIkpYtTw+wEZUq7z6qn54v7nss/qAP5U4G8EbKM68V9TIqrgauuni6Pi1hyzGyrvExt9OX4CVBNlRxX5EPunzlTETzPC6riy4jeV40II+1WnkR0VkVE5299ysF3kOMVHL1UMBoA7ExeQTEKdbshYmYcC+wWqxLRefBZrCAvtA5egtEaK/CrCI29jpv7ZA6tmnOS51Gmu2r1ZFjpoHy8zNXxA+E9y4GEGOBt1Zli/jN8qa/FxhOtL/+xNgFM2yd3s/1mtFu3jlRa9X+ivlcAb/nE/j6YE2eaNCtD2q9n7vdjnoCGCDmLu8qd6djBZnStSu/a1pMrrQRX5sdK/psYY1/kygVRL2mZKdlYUuyQ7mRef1IeQ1cxQOiuo31Iq4Oaw9spKnklxDpbXCkjyngTltyS6yEX4/fyQIufzQaQwN9EvCFiJ27MIZbP4QJBBhklWY+Q8OkCMvUTOSz3Q0SSDw5QGHkmF8CaPpJfB5aL/dOlyR9Y5aIPxYiyiQjFyzloOFXCKRH3H9k5tDp0QA3NY4KRCNxmgkir2AWWdBnCp9JVR8k8cTpDEKcp9w/+YjrlopGtpI5/1SxdJxtHYSIIwj4hLrssxCwFqOtDDVRJphVB3uZmeEj/J0s+npZ23BS6EdhrYhP9jqrO3OCDtK8zxhVFWLordax37jcvzjCHwTCot4WUfQCEU5sRnfLJoGiMP7Da+m81a8O+U1sscnuPzK4gN9/LpCKXVZMVt/MVKnorw7UUn6QIdFYBCR6sV8BQnHT0rSEtgzTApWqtUSJawvKmSdVDGgzmfljE8b4WsmD1OKRjCGmx+BD4rDKnsa7le7v5rFPLCRwMdEoDsHYOHYd6pdSo6vHroupmyLvTa/A8XeAkYPLlzP6OU0GQmYpbpu/1T6JC4qHTw62gYAUas2T/gdE/ihRudcv4HNTllFafX2lhHF76ZMsWqr9WIP7GiH4WmVNDebzmQ9XpvE+FnTdwBNOgcd6GovRpk5lkwFi5q5WDq1Q1J/ydfIZydDEsiKGxmqRs3zfBA9zicz1gVj96lb/N6bE9mrsKYwXJDow7W/A6ZNHODbSmI2vWpM785YnRhhpwgpS98mc8K8kb0rAFoY768wlIGJR4l1we3ydc3PonY3ohRumQvStNyAinO5qnLX8BNeXfhvmNh0g0JNeS98HlmDmoxV37JF3vMjN2L7rQaFvRXnd71it3I2jBZgSVigSXa51Y3m/4uYVtvkrTUJ+/s8P++PCSSZtuf2yIZ8ARZfU2K3dFLxQiejJMue0IlHyF1o74LY3SQBBconhiVYlR+R3S7m0y7ZgIVP4k548IhKZB7pr1FMZonz8Puf28DzcEVKPE2ti774P7hXcBs2w4UOkrdkmqxMbV4x4X+JfzNCQxPhcgEDLZIjKpr0BpbKeO1EdCBwjC6lPFaqvpalQDiThOLA7Mls1VWN++sEc/YdtTcI2B0yMpcC9WfR+Xybd3SndfDZ7/tEVhKxd0MPDvuhpm1e7AeW5XNmWtZxjflMTt7CRYWlzOpmFSRejizlzhue7Wij1vxCl0Ksxo2SQM4BQ4I9p2GbQaMgmgsxe7tDrkt7AJ7VopklVaD8iox2t7NSKt+EbVBEfw8JSJXy+7vczwCaE1zCa1uk27VhAhalW/K6FmOL2wN3933AyVJ6Jcs/hqNjgziOlMaJnUb7/BsmdyVZ37Z0Oj9OCYKoaHh2SMM8kpd2vIlf3/jqfxoA/EGiRA7e9HuYpj58HgaJxwcjJKib4Z7bTd73piZ+ZZE9Ntc4BQI21+1q6FBSiU1gm+UvCPvRcXe/ZhKj9Gwn7V6wKba7FXdHVxMx9Ijdh/DACj5CNmGbTsWzjmpN9tpHMw0LRo8C6/W/UDJ97i+tsd3Q/hPojQm4rTOwup0mGfgVYuXFhxEq8VxGUtblEDzAf7tmYbUMIQ9uBAPKyW9GoBdSqVeHYGl6+hn71M3Utmc9H7Ha9L8LaDBDz/lRcB9uggBnpZaErP2SAiSRiTfG6urQ2VJ4e+MVEbAqQYmRohdb04oY8Ras0oDYWIZyy8lsvXrdMFZCjAL4A3rjNXIZaRA7EoFbQVCY7LExL/7bn0tKpLmZfXLVWDqyZ0qRurlv4yDJFKC+ubn1Ige4JF561zR/wtJj1Ktjgz0aakCPDsXM1uxFyT52o60LM0p5ISDU7Kza6gq+yM5HcDe+GJ8sJ+LbOcFEVU+5PelStAbJBprks2CcSGRLJcyR6YGYhpco7bzKrf7ge+OgNkDuw32fp3VrDo6zd+/LPFcldUpMZD8QKTXK7TUUs7pze7UAFCtZXcIPjN40Z27zXnvArSykVL4KM6Xaxlin6K6qfVAZFPhbB5oQB/MCEKsVHF8uSGhjbKXiWUlg0P4gwAaX2EClvfV5rOTjHX6b7WspA9/l2Q6yblEd4yBdQuEd18pKE1TR1E5ZN7gmg9nmhiiLO+z1yYa1PPdaW5Jsyqsqzo1eGAhYp51iIdUy5wbWTu/OrQjhgpKPTKuyGU7c/3W8LWi/0mM3F1FxuVcOVuDO/BUdywafk0cQ+I9OGx+hvdBuwvkCnSOLl+fWmFS9wA1f4pB/SsRUAnaUT6QiDio8vHoLqIggM4LU50HG5qmkAYEQ/gsBoM0DyTa1sat0MEnNibFhCt8fPd0d3ottbj/j2D5BXv+10bqpqmJPAuExb59G38OJrE4Z/PGvxpbgzabCVIdWSauyLpdD9R5PFjsdgQ7HyBsc5duf7AVV5R8uTHHq2b88XYxVJMECZY1jkLPl1SRrTjjne6RbCnDFDMhhvqgSugZ5hCjmusmp9fQlX3m4PdtTVsS0j6ZHngsGTjK4NcUo57U5IS98s+nxDtSiGC7/fblOfzT7yXpQYTbR6R4HyVwQATkAfb6sGzWAVYKFoy+oPZ6+XwV2wDHKjNRAySBmcLkqTan8Yn77NUoUNd9e4YlIYgXUu/vtHGn8ZWhgQUBiDXvvIg5pXA+LaV7l/yagaJYjIlpUoEH/YYG+7jiAVfz4p/PrTmrdXiBZBjQ+TZ4hG86t4S9G/kEUz9+ptIVm/hcpQdIBxkJ+imOhX+8JK85U4tJmxmivgSFEL0Yt35yqRpXlicUrPyk41+GXj6q/8kUyu1EaZ9ZNabbEwXT0J94TcFtCL30w74xrH5iSqvBkZonENrhHYbQ6uD+rxSYTezFWx7Q9hGnKBJU/G7Gz9sH0RXv+WoR26fCyXeKA+rNZBH92fDVyBJCbm0e85AcW0jC/RGgHVKeaEurrImYtzJJKq08TG+ChN1zY9k3bSrTGCE3cSOVAngREivr7U8u/88JM/RF5yvTBdhyyRDRLRzbWb/9lYWU9ELNWWA8INM4oNYplLxbPwbV2/PIkf0tkasLXMB/ESEa62Dj6RN6dpfwdn5/FHm2iZsPjp2ZVskMe/OazSmIFKxXhmIhTpdKZF2qBSDy39Ym7TrGSzJ9KZYL3tzm1t1J7c1JiNIBbERRPDIfZS9gBslUwyJULIxq1rybwHaX+sfl1wgapQ1hW0lR2ojRbDoiaNre2oNOjawT4af+8laC13VXdnP65GCgrqmjz/yHVrkffBjO0H7meiraIl9gLcn+h3VwzW+aM2o25p+3+vLu0ix0YO46f+gD7WwfYtGXZ6gzEwCuBLganMRowKbKdTEEXPhhoRZuJr2ZUnEtxcV5M9Rz8uUoLKzKVNO62gwqT4rHaXmhdaD5LS4+Tzes9iRr1kZAjhdf79Vq7g0be+f/GZ6UL0Z2g+iuQc2aaej4RPnvXhijoNqvYJ/BaOwi4e3fhLblbRwcAp1K4YI0y/LLO28OvxrXaD41vb7Nbx2x4Y/Y98wri08jGdOp0JCDcIt0zYMiOE4xwdYdcel96MKRm8B6UE0xrkZS0CPRwj/i0NZCJmzWdmGIjZPSsmuBdtCpUBm3oWZc+pMoRpVLz7x+dkdsGrAlWP6fEN99V/CeXvH24w6pc05pg0jzV0fcScZwP3E8nDkQjTjx5bP8YVyy2xsm6hgsRRAwfy0bpUhFaEa/W5ZbAKkl3N8PKBhMsEnamAMHMNA+p9+aetpB4f4qsRkmkshzwQRfyAecgJulAQ7SUS8+3cgixMuZIwgJFC0IZgPLXyF7cYJjEwwjY+gUFcAfVfI0sBL4bahewT4EX+6mhPny/JPdX3epyjC5JO1QHECgxRQT+A3wNZgAwK8/15gUAVkbcFaHiklBQWEExaZpBg+XXoHEkBFXTnHr7Xx1JcKTZ7TPsHwFJ/0+X2I3k/PJNPZehugA4aH6pewbEC6SqlyeCE12e9aREvMsgstLm9NbULhO8fZm4SppegociSCVZDwgYdru5ZXxqUvt4usY/tE0y46+5uCAMBg04FNonG/4XVIVhBJSpSW7VKGhFcFQ0Dtb/cAax38dJvdI5WwmCzXfg3fJiFWZzIh7N+VF6Esp6RtJ5AnuBsCmSHMpnsNKGm0t9txaKyqK9wsuhUXxKaB/fSnsSCYe0AlxVnE6FgOtYMOf7czP9Mco3u+nCbDA/ypxE06sEw0igDCPrMSLdVkqET/8nZmDPqXKaqodoweQ0rnm+iR8Taeb/NixnhL+F21N4rXoB1BW9jZG2sC241bm87f9QNEsmGvJi0bK9QyWxhXO/qiwiUNy7K0K/DELbMAgPW1xJ8wUHbzVesv7FcKf9KhuCYCyDpEAzp68g8tjWU81KldV/dW3VhvMEOPK/WkElTa7mHwlCPaaBvH3Bq75fqEMnJE7mLxGJ9OizL83MzojwSi+rMmGNKF5momrjdCSbMU4U5vfrp9Zk//PNwFqWe5b2MBLxHSafMCMolh2hmKXp/zgPoJ20ymJH+cBw0dRZI4qVs0G5TGwey3wznJ1tYHZX5zjBjXWo9zpFUyDsng9TI55IctpB+HeFYW1BkO4RHbM5nShJE9brOFLECCVVqNuTEN5us/MpJ3e0VZbiykjw4DaqVtSKD6vhXHViZ8wNw1bIuOyeLOCDt4Qe0+S64yfMhvr4S+T3YgianFBpwoqe25tfyLToogxnedRtcvN1v2U+DKI/WcrvJLumsyrs1C8In+830uN+2plzU4W+PjnXWNpNA7zmXdcV1ia2tICHABuX610IrkdlQk3vBt78eu0+LUJABCy04bvy4vONu6kUaYmdmh2H4QbIBbn3Wj2ziYT0PVSS6JZCvkaZzHWWxRXmoxsLRLyJPx6IoZi/hUqKoMjEsW5Plu6AxrWo4DnZPEE2l3l8on53y+3eeDCUykwn3iGUeXm+zZFOPXv36EKeLHrYYRAEVtFaczb/EeWbSDB3gA+wzGnWmTDd4tt8v5GK+k0JbhV3I8U2BFUEewoCwLhjngIOGBDdkrT/9mZuQyuqMkdRuVTX/FI3SKHhUrbagILoDJ111clCnRaHfebRAG5DjUwdFKcsqEonHfJROuw7Qq6riP0ZK2B4QR5xb5YJbNTALnHd56ib6ahuV9FUmWodS9tYo8TJoDD8FwsVnt7fH5EqkDhQ/bW1DFayQsNjS+OXYZAtzrTbDQW9W6dctPZa6/duN/I33VIfTBcMFu7omJny9RRMFWGlw0v4chlmUUpwJ7Fv4KIjWFWOrlbqTjvAcnELf2wNGoyCQX4plGAldPO1wKJa8NdVPEotDzSATuQDnmsjyO+ds/rO4nUusq9xbcPdmln5TC90SbloI2oQK4J+lG88B2GgSN9CUXeuN0vlfTRcoiR2gVWx8MW9J4PNLKihXjQx/el4j+fj9VE3Q0TkHr9OhqsfhvIDwiJO/DqxlCt5nAzz03xjQOBZRsf0qFeSGonDcevHokPpZ+ofMxoQkgxgfu3T1xnnPwpHmPKv3t2ERx6tw4CK2LS+aoSWEKkJZP/PoEijbl38INyTeMW1oYB1vmwhso1NFYRvwJq02DX3euf2EOozPyw+lr1qpvnenQdK8TGqRFDqe6apgldOKy7nVY3Uqk3cDbZUSq01cF1fJA80SAbHqLjBexSwcZH45DszQn+ugQQw93y0lulk/jatkK68ivHIoGwbMVz5oQaFZwlXnR6tnaDLjea06A+OFzfrGmS/06qPRaRL5mgOLwDm6rEPDdwfjMw6HXGb193vG1izWywxEOJPaIgsg+5XAbVmWMEYw28v0iWpQhlq7g4uQudDJM11VTaAZHMciKjVXxgtDP4FXXMO7wFN4G1S3S7KDs6YlCU+fcPCfAlTn9iF4F4mgLr4uniMIHs7fSy06fJr7oRo61IIJT5wEyopw98QPlfRGdh1XRNTbu61x7ILGzOvnAIo2zI9erjl3FGvUl3gXpKesfIlXbUXuQ6dRm+dTvbSYngLHyxsuk6/0PuXxTmXVQLaqOwmK0jHsRwXUMopo5VbtR2byxL67wZJcVHSAVI8a25ToyHWFut33DFyegvS5chI/45U4EV4FCp6sUSSCjHxncpxcHKKbUdHEyldFhLlWMW7ABrRgDPb9/ku0IyZ+ZHqOp890HJzvoXd6HHdZLQfCFyQzpX/rgtKWCbTtcKgX6626GhGmMt6UCAFudgUO5/GJsIcL2X2TP7iH1l0kvvEVUmv/jHRS69ZeJCLExsjHLARY3fotPpvBVqgqKc8E4tseMoncvoFmC/2CGL1tumfHXpkjGDNUpBAAewELNLYMRVucrVlojXJ5Kwi94vgXFBgOXwnhgWvxdEWgXj3/WNBSiqe0VXFZuJj3Dn0ItPWWwi0PEuKR3QlQ8fKah2uZ8yTdF7+TwZkKLKu2jpGpBIq5FdmWQ4EKebcuApF3x36ZBeuk5kxMAQM6C5lGqyjFJYEGJ2y708I5sN8KgFRCJ5+2GrvHFkIa/em0cg3f/S1JK7VrJbKH0gxE3tLBs0IL0BrQSKAROpwkJzyYSyOkNnREbRI1PBXsDTFNB7Y0V/9BKOGzxZecBqwHiXaSkGUCYvPKwyVZmyku2TwWtkwE3HMf1wPh8LOzMN8T7GkilIo3Yu9KJmI79T8P6ReYlJqT1Ib5YzKCF1NFObLLZULhd90DeFjuwDCkkTorMi3CaETvxkqbLKyExCWMC9OqLkETb43C/w9FpCjBWe91U8o1FNtx662MDob6pj6NeY945ggZCDXaX6ggc/TS2D5d3rZkrYnHpvfLiuqbJ7ugOTDSeTx7ms/fRQEynts4bj3oyre348kgJDLUa+tv0T6ua/nAE2zxg5HTn5BVMXb6mNY+VsMN85OLGN6WKNRVj7FrT1uE0fRB5c3niNGFwJ68CCvGeIYvLpM1NPLaJ8+FyG03G3u6QYRQ3fB98QdneAVeLcUUCl1dbkTlE3SvtE9xYtpjzSUHVPIiyG/jVtwm147Sqn8qk+nR0z2RDBsanGlLhKoj34aPSXi50hdX5/uadaoqWNCp9Jiv9MEe4ZXSNp1/xoh3DJ+Wkv9BczHnAsKMtfFPUl44Xu6jvtCXeXOPNej3n5HWYy737yzGYWegPhm9pAoeEYdesHI80RirFT6X8Vzt0KTDUS5hjGe8cKEIbxrmXooOsd+VnmwhNskYthUHPkSUtVMrQiH3dpGaWchlxD292/phOKf//gs0u9PbmaHKlOcHhiwHjUvUXcP7iD3VEUKGiSfopODOqmmUZ3JnjMKNVLBevF0mgqybbfckKqpdrKt0jtSkRGsvuMNHkHqbgIpzOpATOTsv1srAXldLQ677R5eLyZGo2+qpCyOas98R3lnLMoKCmQCLhQJbM+gaH8h9Ka4cGCHTehkeatxzkSlH5jvkozlYDpLu7RgiwVfKL5ZZM7PSeRO/RPk8SNBhnUTNV17YODxdG7RlQkYVT9LRhWKEJxMQuZeEeAuI3tWgWtnbyoDuHXUm+05ZTavK5CcA5HpLJINFzE4XufOPP270YH8k312zeNfC6q4Xd0ZrVG4LkJfhlBvrxMGIkl14GDTWq1oaGZhBBE66nh/FjDyCYs5zxbHjNuw7784Q1CtaaA3Va8dwArplTYxMtzi8eI1WDpRniRWW+fJxIoUOVGfct/nlTuIS4dI2Xri8FcqqwxmFGagLz58LBwsihqucDFdBcex2ceBnJ3vYjjjEx7RKN9FKFNzpsui/qeBmzhKH8EYvI/FDgb3Y/90Tt2mhkqgQKiYWr9ZbYXhXVCWt7/7rBvgfdnQZcXQK7vFSNcigaG9SElUQuhnfuxCdkKWc6b6KX17hedT88dP+2RBXMdPI/ER4j+55Y3oKeMfB7s1J1+PlrkmjQ/xNMp+RVugV3VXIVDufMCr/oRQoopI7mTqMbEovQtcLWi6+SfBk6cbJqvJfuZ7/VMxHrUaz4/MJcLBhH1B2yBqhunMQoAEXqUkm6QLsSK2ui5YTRYj1aBMaojjeJB4qSHIiepYsAfzFq2IgKBEQtHZZGu+/ReI5Bymsw4VWF3Uz80ypjEFpBpLvhFWzV0h0zndHocVm0GckvXceeDXvb/2wo7VDCZbfvR8kgw08VJv9Mse+N3eGGKCxqAI0wEH53JhmNGshm56XqoOuvy/X9oVohxmvLSSp6wC5IV5r4GVoQ6Ci8fLSfPygjcZ05Nxdq/YVRaAf5GXl3P1lFFcP4KELGVmlkC0CoWzr8QmY9gmUwFbf+ifQGAWId+AacXZmaya/g72TvsV5mqBOS4X7M+wj8IVxD3nvLwKLL5qqVduQ3eArlwVN6rWGt9TErCjTrbytmzoOpQKErPfTyClH/sjc41CW/PiQs6iO7VrJ8cu+g2SF3KTBorfB2KVFn7QCoUhSlDZV5oFpba9NuPLIO8o5MAiod8ISwrcbNTK/oZ6IMRUGbzc3xeyxNJZBovMPVVDEgALBBkjL4FuwNEfgR1aSisHfrNAzPPt22+cctfy35MOPQ3H0usXL9b9dxsM1/Fl2Czj2lZeRHjm7mmbuJWNE1Wjqn1ARJxyApqj3MJmleQ2FNfeCf33pbsxvPTfnRFZTAXJa3wgWwZEYK572RVsz9ssIIggDaWOoOltdCiqOxtHPxmkGtvO0cMxdVRBXA6DydOkoUJRCO/9tggYqufaiLqYMByOD7h49xXDaIYgjrfGLdxEdSf7zUdZkS0QTgZMY7EvR5F+Zl8q75eduXrnpCwCHNlRHoykrLReDi5J7TnnBmxHQWb5FXQn13TiGeOAt6OXUxDWwW+Fq0Z+OcfZX3p9SpBs8y2pXCLbvxxefwJegcm7xJjup0iPy5+6DAteEYhAeesAJZDHdBw+E+CVTwpFb+MumwF9LFdZuPmJDgZe1C+FTv9yGaaDJduwbTkDXkVRXmxa8qmG6hmX8uC0OaOWt9vU7ECNoMQ7m+cTBxCGt0wI2HOVljse3x7wiAyutiui8EFMqaR7cbsAn9l85Eh2trbgBJ3EswqF/dArqOEwVI54WyPWDRmv/Il8VSoyAw9NVTv9a/JidZr4ykEm4gMYQUJfXk+qVQueawyIr+e0Aie4ya+o3TuaGMdu5qgFNK3QBNGM8ZWkh5qSIPGaRREyoIV3VBqO4eg+LNm9vIkXmw6a3kY5EHOH9ZdfYtg+Ro6o1AV6RJTUgY8Iegit9KiJC6RBTvgUQbvGAN0I2NUSDfvkMkq7rbfMqh9yHr6qma9/BpFO9jHfnodO2aWrfLN+1U3lbvMACJ8ryqWGsy1lcCGAhVZKY/dxt0D1bI898RG99zgmJpifrtO4CGSGN/ZseDC+U2NB3tZJD9pM96gA9LRbfCmuozsROsKQNhYBTc8jlIi80S44TtmANjBDOtRK9Fs2ijDzI+8TVBxJ2dFRs4U5vep02SuVZQ70N6llIK7a/Dxcj+JSmYoUIjv94GxHVFjy86dsaU+04zTvnxyt5JMhRAnyqWSsZrCmPZmVyScgDEkKowvHXSMoIx0pnjmHFfL8LcbHQYPipC8R5CYR0zmWP5kcfkxoEgW8hW2x8wkCoF3uJGr0eY/M3w1s1y14VJ38wONIVdlhPCtaqmQVfDkT4elhTNvBy51T+EMoV6xNoAwzuyFzECRBWSC8+xYyCW9BUanXtwRxX4zc2uGTY3fUFztuD3ewPe77NPuG02uyLlLeWwYKk0/DtlEshruQsQPoeaJT3SdPNZw128VA6OSRvdT9UKKFKRQuKY8qFitzb2szoPvilnCkjWe3Gmlw47WzRXWKt2uj5e/lNzxOBRVGiCKUW/BlU9FAuqWHiCQmOKcQ7PgtsokpUApYHR3f+1zu4PBL6IsRymIObrh2p4D2E0iZPXjT7FeLyfUD4KP6QTtbq1boryG7YYJ8Jfya5ndlHgdlCt9M8m68lS22YgKqhnr3ynO2XZGc/awphNNmr61t/dH/ujP4OTecIDrbQ/Ho18ip9g4wujksDWJyaYehD1+dqrf5cboPMOJeWghYnU22EIw9V3gHW2P+xPzaHrsn97y0YItJusfsD9SLB9HBYSapAoChsK6Sf5TIRzC8WYQ4PmFFNoq0YVjPctXoWORyb0aTgj3D+mgnJ/zvKTcOgdBvTJHsQBSL1rMGgwk5wpCJXJhKJngnHcmBLu7mZNqZ5gbpUM99/Ia/PlG04TNIlHYzYq85DgMq3Dz/+LHNAc/UdBsemsGz3JFQqMNOzGgqpa7Y3zrvNH+o06Pb3U9lnG2oipyaDYr+5RnTVHzBykP8BpK4XnnODuRlPfinz6xwm7lyo47gHtbzzEcznKveyUuK5ZkEu4gs/zoZJMx/+GddskkSyV5b6k8oyi/iqEwsGjzssmr1IpxVWg1/luc/A9PyjSJdl4fcqj8/mssJhzwl/z3PvofhOAy3u48naz4yHgDKYZlrN35cF+Sy3MRL6FqUOJaKUxIyM7HXdv07uU0W2WkieXMqzPkg1bugbUtGzwrAHj4h6avUUxm7tgrEbxAviRzTW9vo9NsMC4nmeLyWzMx9lwtHE0D49zHBtokhz2SMqqgzafAL0ard0VoaVW2nkpr0sbkLor9nIQZb3ngcugnI0tEgrEXvljQ8OKtJDU/eIVXr6ypOxJ8sKPr7Hf46I9+chHUsL2gI6byfc4D3m7PgVa0W0+sbzs2TpH+KThBb9oBzor28iS/oHSc5OM1lb6sHPd0ux7giKMx0L24OWwxKdBTEeohV4xgD6/Kb+xMjA+24bET+GCp27jCWjbPdXe598r856i2uUrmHlqop+NQkg0shhY4NePC2g2Czq3LPhs9a/GxMhUhgLxRnIXhA3UpULJEpYozeEZoYn8TJKnYe9IKsZbydHV8GDDvTxSbOrbpeuiXIjL8zeqK3Kwfkw3oy4vMzGa/qYBvezZKtjPcmNtmJJvNjgYbAiGL+cFf2yjIexM20KGgsA0x4rTJNiK0FmOpYDlJe9uvmH4H9rgOnaiLH67m0/scTyNLRLQ//HAgmr3DuXjMEWRVUlF0WOQAJDPCT3Mn56Dt/vlLd/u6CAnI4/S898ALq21BZPjpeFMkFVPS+LiyYJsn2kdoO4P+scnY+RSRpp6cs47kpjjpNWptM7CUoAgwZ11R3x+cvS30tkgiG1KMgw6j2aGw/gsS4rfSDkJWzdIvuoDwZPpRO2ttNRR0hJkSwb6pkJaBLfP5qEYntFs6YwG1lYFiqKFTzEj6zDubCwI2j6vzY8URsAMBvkPFZW344acwYelnZG5hAgmRG1ugXznHrjHIpbcR7EaH03ATl7Bv9uo/tCv+bUUHDa23nokfyXDElIgsZgcdJS5+kSTXVILTKIHDzcKGco8+myhbaURyTf5p1hoJY48Z/u4wISOCEdjXFmW/QFSlRy3jIuMq16JGbIbA5ZZUhFnriyEqbMW8GNldSYdp30rNJlnnl9yQviW2EcrzQMy0Ua1wCtKvQbfS/4sVEycG5m6Jo76LtHGHv0CWToNt6clnKaoenfoiSvaMlTiw4NxI4FvARtPSvUaJYdpMo7jrVUrX8sHngaL/1bnZCxafYvb5GbeQWdcjLGCWBz6X0bcGDRzn+lCX6thM1sxFWbn1Mcvx9rwME58A+ssioVZuoTDP6J5Pcn1P75b1eVSYszC2SUR/ULCt13MZR5KrgWi2o/NP7HxLj5KITqwEap1crXd1AJFXnM3WuNnSqsZYC7vljVGAOZ61V2LED0dbPTigQ94Bl13w3iC46gr6QSD44g6MpfWvlqEBKHVWp6I9wWQNuIWz7aopRZAoMM/AfzqTMuvf+/qlE1VAJ61/e7KaIj3HqCwa6hqQcndgFvw7J/lvkegfId2idmfw6Qf4tPNRygHtrd9my82xaGE8q9VBq85RXoCzyg3bAViBdWLYOlaZPrffyeSyOvyjt2/+IscdCfkPeuzGOZfCG5eGxumaZUGTA5gOhWvXa9GDgatvWBjRheXh29NvJRnrT3gjQDHlVWSynx5L9savlKrnJpwpqF6Jh4GtQIVmLhKz0xPi6sOup0y3p5iXiLA4wpZW+A5ZC3itP8o00Ifl7hBbpxafGB3pU19HVE9T/fkFWVYoajy5jF6XfwumOu/+gLzPRdHVpes4eCrqQZjk3a8slwZHPgmpJnH+YzuVkbzTRcCN811O5brMkLtmMyfUGuMhXJMvJFe6xkEmawNZnEADpl123VUxfzpER3jFBCtzdBv2sq6ZqTWh+3SqpXXDWKclw0FOPrDQts32FL777Ir7OmpiS/pi9PzX9laNDwFCw0TCyXyjr1oVzVID5AXPnX08jx9jYdGR4x6IMU5sOtKvYjyasvdJqUaLzkABs41ugjR2sD8UA/yKpYbLR5+b97XxEzH6FuX6JVU0gOsHF2iLkb2bxji1u+EKArik+iEBLazl/81waSzGmrpBTgoW8ob+aur1/+eQAmS8XgQDNB/May2kO+4vvmRjZmehxsNJHTaVOi5yGmiPnKbuTGTjTXlun8H69FKgi8HgM3hCNH56wrHdBn1VYI9yLyuqmqg+Kd1rI+Elar8W7TM6agjqX5Zaxr0nQRjimZrbAiX8+uAJr90RdoKnn0Co0XxlWJbx9TSqE+1s9BnvowtFQmW7/T/SnlyS6qzU0ipyw3A9SB8gmU7hGTgx8Ie37c8UIXjdfrUn3sVZK8EMeyxSFiWMazFMfyzMx8u7ITQvRBIV+LZqM654rKsMCb+Zk32ZcVG+sjOknQwPvRCLak91S/Iaw63xHGFiTVB7KPNbc5093N1D0fL6RQvZhtqD4crPMBfEHhCNaqhtmqhlIVay/JG4h8u9VrdOMNbcdPf7ovQ+ZYCC72Eh9oQdK+0hTlBeKCIZtxlFLzsfMdVaR0m2j7JwUANp8SNTHeGbcD+Qf5Pdy2NAuYaEc0C+g9k4qstFiQRTgU36TILi1N1kJr/JwbSlxyjq7C1m+uDfG1VKWELdi5OdClpqVJZ7mo5XVoRC0sq3pCaVdtX9q57xxmXkKtI9bT41XnIZp/eaDxGXAeYbaB+Gc8mgWTnjBjGV5lOP2E2rrluRCO7vKszAsy/iP2LbMJhqIa0ws6zP9uIlZHmpk425rgKF/NBj8uRwUhHB4Hr2h+N0LMmsXxWgTg6mgPVdbYfm2AQD/f9xu0Z5Y6jmpcz8IKADjOUQ0VY/JR3j7YIu+ytynFmmWWfZNNr/Y3cCyyuTaVX5BUplhEasUSaUb6iqLlsY6PHDMZ8Oy8ti+Lbjnz0veKOrppGjNJw4u2L2U1aSrobsqEgywvqez7LlrbruqU57NQkoFUF+/qO/HUKxv+h53BzHoDTmFfG12ioKemfEraai0dH4lsuqM+hz6SmIoQ7okIMBHquP0qBhGKR83gmgvzZXzihkLTFIEn+YcczirOjRJm+lKz/F43aDYikHIEEAndnQ7cxKZA4XvcZHFCvvCZ7u755OmarE4gp1/CgTZFAfjmHwaomTsAqfykqD356LZUI/w/zegWmIwcVSkw5Ckka2kbZ5nsSNFU8iZk07XXunE+ogoo4NNiDYiRDCWjr3HCZ2VfQPlYnsF/qejHSqDZ5POATtsF3UaS7nVHDaXsBMPyWIqU4e/paOymx35zTpkvgNA1hy8uf54tqSGIcF/igX0A0ZbN0V1nTBboAMBLOySNrhfVclDJcnrt/ZMvCRuThWwgHDidMohDAwhDnKVCPBq1ZnyC18m/zSuHy1alFh7cb5oLviAyXRjqKUQSozGnFD4gZNAaGnvfVq4JhU9XQ/UAQUhFunxzte142RtpTHPp5eUMKhHep5nfQx798DvNUIAknMrgU/OuffnmXa8+MzEjWA2cT1UWYZtHWjRP3rTY3oaAI9/0DIK8wLETPFQWIdScxQ7L7jPT/NQXueYCa29iAQ7BWXfoJCNR0Fs9NW2J3R+39oW1wvvEDmhflD6YBX1Fwrb3iu4llBX/jNdyYBvKFzLkbrEey21icMD5d0pWuori2acsDQIBOSxjbl7zOUW7WQKONSm/aXJVVwOMQpT1dqs+x6NMjdp0IwGHLdJAwREUp2k27GXqvBz8qC7ulgd2kobqHKP7zgjOdChLCuZ8t6DfTH2+s/LY6d+2zwW4oS6uQyJIGeSUD3yLUV7I1842dhHLVuCLHuoqZmpvlzWiz1M2kntiZnoLSPTZyxFc4Ibzz4La/F3V0Xsf+yNfV/UQe+3aOrGnqzLWhqZb3+zgLaF6USgq15e+C2II80+8+S7APdwmfAvK9Zsmr5utzUrCJpi4o4t5NSSkmha9XUsAYaweDkPttUappKDHQQEIqbnO3W4R6tz6DTEVJ+4MDJFVUHzYVkN3pXeqlJstKT5Reju1gSBkO83KDsLOqIOjHBY2d5FsY84UZJokeWeeACv5ZzNMp6/gzQEIA02qf8b6XavDt9p0l0QBh8DrOasOSgj5Yr/ayu56HDDCLlu5amqd8qduhk92Ibd7Qm2BXf6h7ecAAHAcsTPy5yYlWZSii5olvsm7sRn9aNCV5n2EqItvLYmHaChvii0jcw8/cSLOL/3T7nyoOSoQ2zhwQpWZhlP7yytewTALtn0LnYysdRvc2UpTvZb/J/dZ4T+eYe2a6u+EXYvgroWg6fxriiY+rfkgcVVZ6TsknD246dwZyW8klyB9j/AuTt/4JbIKwIfG/ZaEx6jCvduuicCy02ycZrr/k07bTIEFy6aKUI+/ACZN2nco/hcAVNQrZOXskhInjHyiPQmcgnHqJbDBuFNWRAumMrvfbzSDtiea1BkxkJiUHtLSKUsK7L2KXMeW+fA0FxjvAk0vFLLH1UvI6S0WazqqWsrGj6j8e+y00eCUWZlp97OqUxJ/M930um+tUAV5uaofTJ4v3i8P3ytJrVYAEqbNY6NV8Vgd72vprAjS01kg3KB6cYSnDfGFcxfIJmiPpIIXGJlQwNpHM8HHHcmpKy+tGZuQ3/wAV5txskIC0jGUvL/pjqXyHKGEtzzDtvDjL+6BeQpfouKenxE5twtBJ0yGdH1AT5VKnz97kwMul9sbOIhxRnK6LnjnIztcochDfVTso2ChQmX781ybpG4oQzi62nvLGACi8LntgDCa1Bd6XvTnbct3FGcQxlQW1kF7amLPxczAmpA2HpPsjY0q8Uw/v0EPV1/tp3LQGWQkCrEYtCpN/yjAfeoNSAxMkacRC6jAA88dfdFA87WCsxPnA6/y389V9SSMmTEU3fL6+XOoXdUHJEj/yaemvMy5eBRb+FqBQqAfVppIzUlwZe8pJQddAnZz2c7gsKBrnQSB0W2h0wlPUl0oTZBY1idWiMULTn4QgDqv2HBBY40GnOK3YmVjqgpeCRbSHi+uh8c1FZtsV3R2rCMLn3/KjEzVx0n1e4L5j+T4BBXzfWjwFhG9Rm/mey+h0CTM2Obu2B0IWjZ1Z6Y+A4yZUt3FYkBkNoaeOjni0QqvpTZ+QP9aSdV6j/Hb9BTuBfpStKIYqLefST6/tv6opBcU2z1Ogtg8PcgqGY3KthLYjHvkk0uwJvLVL2YvZJWPh688sY8J+I0IEgj+/Pjit3zn9uNQAhQrNVbJ+ErVB+fyv4bByH3QEDZ7Mw8P7Gec2/AD8lcSBqrKPXBrryBj65z4ir6TjkXiQ/G5K8CyfZ6Qn0gkNmQIp6Wt88f/V3JJG1cEjgNpJG/iCy3WiGNqb/gg87T8NSZdK3EM738bApzaDMMZs3bTzq8tv20ZAZASX7S3ZRtIsrFa5kRZ4LGKuVc0oGZMOzyk2lnF9MihAtmKLhMk6i9R5GBmRazzvp4f+RfRpQdYURxZXR3tt+ahlAK3Fu5f9/UAi5y24rt2g8olLvN5XywOBhgHa0NZQuU/Awd7AZeIHvYnOgappStGYJ6RW0lcXy4afextoUHCOnn/iDDc4Njnu1JWRmBVORrHBaF7Ea8CQQlgAtWAJ36C+aDMID3dL+HqHbqbfS4fQwbhFdNmI6KZ07TYWkBedrY48YzZwQgJp8DKTRlE1IGQywQwJ0pSzu+uP5x3OzMsRw8zeGkzYjsA93LaAIBK5+yZXsjMNIHZlUgU1jPqiZha804+mKIlkay++bY5V1ijgzu/23qyDIZN8+htEXQhV1JOmYcaeLnuoOhnbzL9IMMx9nWXTFnCnLrb3JFApAdFUl5TIFcqji6O1ulP/3+OihVTGGihprIyzLXsXnI0bpmO3JL/MoU1qaI++ge5WIWe0kHltXP293IIETZeYwMVu1YmzoJviTiSocDSWWixA7drKuKwUOFe1AcT3YGSl+MgiepDVDuTW0wHzRHt3k0MQZ+GEoBhhV7RQgbcZW7rFuxqXYAZf1sbwbbGVsDbH3N36rpp3XTNpFguIFUMhKT3oWbwhZZiCD0fxZYj2z0vsW9RUv1IH4rJXiuYX27MhX4yqzo6PtmqHLRSP7aKj2VhqCa5I/u14zaBUxw4ry/GnBTHZ0kiQ7ml/t6b9MuhPF5qyFQ1wucok7I/BGGwTDsttTeJXql4/oRf0Ykt4ztwNvsd94OVBPbtqEWLBNny31CPK5eH9+mBu+pSlLnjOgFN5/3uZCEYbjGV56cj0s0C65eHUTirzbLhAmBwdcdWOBynaRAtAbJ23UDRMkMDV1SIATPi1h6ftWNsnUjTK1+nArr3X41lHCyHrtHwsRrnBqLDnEfGtyE2xiYcV3E+eZOSsZ9L3h45Kqka19y3yGgbA8sbV2UsGeF3J1LMsPswQo3nMn+mBou2RMxmcIfxWu0Xy16xf8T+6IP8VadqcKqR7L2ilCf1zcr39et7uspGhydh/fV92vhVjcJXV/0QtHe3Xm+ZBEqGT5159USKE82spzQoKzeHEbSw9feeCPRU2R6nRGXN6Odma1TVCaU1Gw9y0YC0UjSx0cFauH3C86OBh1zhwXyyl/8C75p53bnKkc4L7qOsMZaLNiUer4tqi+qtxMzA2768qhbjkUHFivpltY1WdM9sWXZ8oG9z04Fg4dt1du3P0zWqU6zE8QAwIZJjI2n/zVzdlkqmld/r9RKJsJe2zq+RAbUTXs/Zb9CrJIncX6jFZGicku31Oqa9mSY4B0NxB30q0+g8rBLTx5yDBK0r8MyqI9jjIVm8tXKcD8yBnSnJwnqEIpg0TaAQTozVHRsd34zz0WhxgcZwxXTOVNbZbdgeWE/RL3MZchW8lpyFg1UlSvnQelwPdhs/js57PghYiItCFe1Njb0HkpuX0uDQq+KOReFNIhoMpy67j6J697UBWAPXivNCwQFEGGOxuBusz0wR4/sTDUKawwvDz/3FYA6NiYC7njVtdg82ye6MOBUNWiVEYkR9CNx579eEl3b6ssp5yMavzngYCWaqlqdARvd5ODuT4LqsB0yy9glmShXyitG2QJc/J5EhzcyJ60eQRLdVkrPwdmtj0PKejDe08H5ZYN94nsu8R/kT3zPXpoyzlAGJY3wMPRYJao+ikbEdEvMRfG+nsqUaqCBnlzITSbYq8aFK9Y8rmCFPa23yzwS5oT0aZqwj3BRaZdk/kzv248q23D3cg5rEdEYOROSItF7PPTH9fhQabXK76KIIdSW8hv8QIvVjZ1z0V17RRSDaNw0xjZ86iyvQnxgGzZqYwwRSr6rFO645aGn+Iadwlak0K3zSRVrerZ/SHkuOS8oybS4IXDfwWKs14Q5ZSumOMZ3HhyI1c9zoJFxV2c5TfgAliyRnU+ykXINmRV+Su7XocxnJrltOPJ2mal/DdBse1V6br+DfTlj6UVb8+IMkqK+jGr550Lqnvh555bwD9zY/V4b/Dlx9NQ49sD0DbVS0jr1iqlPbTw6kqPn29pfoXeupxwdR2aPNy11iaGua+a76VvCX34kRFwgVJ5+qaJHdi5kr2UzKMqH8rRq18wASl8/CqJzeP2jebPDVrxmq/NBVWXbHIFqSbnVfJ1TOuMAr6H5ZGu4FUoziewk4lNBLyBe052P+dNbkC5FjcMd5OVRQkFjG+gL+j2c3aDqB2R2H1tvFogLf1ICIbvbAjVt4DFCR7aMZhaTcc0duaj5o3x/JjHqilTTrObq1il2Wh++l0uyfaLKnE3vnKC/b0CcBE27L+Iaor6lrQHaS9GR/ORiSWzvHFOaEWKvn930iaEwPPZt1U3lvleisjDSkzZxzyBhJox204PI0StsOSpgagL/eBS1Sg//RSgD17K1pCXDd0U2iOz8Cce4kAiq0LUqLORp+gi3tqGfOlKLR/UG9pTj2vhSihRMRucWd6SlV8M+C/VT7D9Qss+wYRBOXkfmQjNABalUx7fPNYUJMmMZh0hgVSVeft9ukwwiMK0dx0mDLgfFrVwP0v+tnKLLUNcFrY3zRULl7UNCeH3JGMk3nBDfJl9WM9R4PiVnaQtM+NBIlUVJVtYHUyoyLA75kw0zZWd1xfpp1sev/EWtVnundQvlgrO4KhQJ867/MfL/bN9GV/8kDN5OqKUBG5TRpSvpnlI0jBANlh2IPJde9CG/C0SVSKWh5ib48uzm4IIxQnecz0tNmPkDYk+wIJOcqQg1/+FoJdj+nIUYUxavg3HXB7d1inbZAMufEC+MmS5ZjS0nGQVbdeuAnwenZ8dRgBh2x48KdAe0vl+Y9BK+KMOYiXYpDfDkR5Pyu4sVMBdhFfJE6lffFShrd0Ny0nidi8NiXqMliFQmGTcdAktG6K0aYGYZeepLI548GjKfWeqUmmyWoT/3ETRJcDHUU6hdL13FWbzhZkwEh62xi4Pd5NhpjJ2icqBdKnXkrTHC0HGSmp4bf1mHP9vLBQcHfGNblH4C/jaOVmmPqwQ7XQ0AGE2RJAoDpnL/Kt9oRrKfkhonLamXat5+/RwRrCgFREKo5JvkR/wZSqvh2Qu1sFh92QlV1XO4upcDYrNipw2nC0VwC5ycES4JvNNoI6yWxKy/9C3IG9mt3jt1//2cff5w0SVX5uCgi0Hk0JGuOoFEf+1eC43yvd582c+QU5lKr8xUqcPfgoGoEQ4knJJaMKa8JN9PobicnzACH2Zx2BGtVCZXqzo+TOOXgqrLH05E+dlSiR8j3ISUosTKjS730FdAICTuUiLk5V6O5WlUO5IHal1LouWMhIiv09E80+xAarBwNkE6C/Egg4X/NC2RG/mO9sFf6pBMrOd1nmiO9pFJyVOO3houdan/dzH7J1fDrXV2V2+cewycO/05j+/BGYJnSE1aWr6t0uDGVXE8lEYdqdeN1HOob4dE6I0H7c149TAIgCo0HpbGSu9XMxzneEGKAaLUNJbYBfMfLdB06BEJikaB/u0h+9cshDZe4SDA4sOMfm/xCMbfo8aU0/UHy+8+Aje+Vy9lr9k4h1V+CjizU0BUDrlId7K8sXdE4JoT25IpoiddaA/xGtJg7eIJgK8T895s0odxhUr8hkmBYdB/ehxobNFU5q/bi4ImfzDB2sDhWCvSgkDmEtDlJ9rP39rHz7SCH5Ob12wtgfvfTzZM4P53lUd1BuHilgbio6B66kh1UpQwCsWsFF1UNFa9JBvvn+IomF01ava5UAIpt3aYrXzbi3BGGcdPwjYr271mPJgzR7CZDA+K/dG8BI9n4jI1hQ82IWI32IjRxXCa6i91mZgMx0H49mXM7eXYiYWQX8HIuWW/0/glZ6QCfA7nvMigQRvPlAn8cQfn50DtU4ytYnQ/Mek8jpZ7juU5lOg2lhZQ2syyYG7EjIxNUJ9slV91zNGAFiCU3ZAyvJdYZS88X3IJpCeqRpwd1KN8nKlc5JJ7VQKy6Da37bLs7KLTg/86lY4IUSmIFGwwZvjeJjrR/P7146slztuimbUYxMZizTY1vZ8frUtTQlipsE13yiDlBdYS/Wi/62opbxgTUfZ9VadNq+u0O8kCm1mwwRHxLxOwewjvZUyTdy/6rDMLz7EmUWUBYJDEvsXsoik22q687lTogNl1vlyKlT/WOSZgUoxNEteYUq6ymPJM1lo+vZII/q+hytoFzU/TXR2jEzaPcV+fKBUz+88aesUF25xxSGuX3k22dai7xcGHmSkc9RkRxSIBebLVtlY/sL6DJztBLUHEk20Qy3bIyCMYzHUhWM8Vjs3WGK1lDi1Z7LUe1lUiE9jGlLSNy0/b2QQz7LRiHIVwZlerz5Y2Fxvuz4HkAB8J0jh95MDMBZh+JaOMwYVR3hIh1Rk5tMgJqUcNwLfxNFmolJzaBA6GtvuUQyQnmAyfdlJOmJMgJ2lnkqcWwSULj8R7+2Q1HqPQb7ZqnqjoJt+lk3RiyN4RHfn0nHq15oAbttoMdT8KB3V277u96pGYiHU/hNiHknXBbnSaCCwtzJr/1C+efTRpeM/yO57JqHm6a+VVKNF22fPg5O0J/aLCRtWlNRTAE6bSGvcgcCUW68wwzZkA9d6xMOG90ecCP6Xv+ArQ5FUTYA2ejfQnqQWXbh4pj5kECI3taujHZsA7gbmBTACHuT/4DdSBasWQusPS6jmDCrCwGVZdnFxBe+ELNfSddK323MzJ2IvjENK+Z+S5OcFzo82JkpcHtJqW0KRdRYDA9mnECTIj1a8jYv/1VClLYhvI9kEkWtXCS6pHHleeGCB0Q+CScA8GD7W25sJ7VkKJUXGXlLw3DzqNjgysW2Vc8htDp+kfwCAgxQu8IgMzAEG4yMfnb7CyywR93tvEcK/LwTMolBeEo5MZ59jUU87D63lovr8KepTKJbWh8Fp14Y6MSkBxP75V3/yYCVtjTwD5NswK8u02B64zHuBXlPGMCbbFd736sGy4UlLYCY3vQAG0SHOSP/RxptDlJrr7Nu1Htio+bp29ro1npx/fXGwiD1+6AwJy9jyaQCr7trabp2FVLzgw8atw8F+pwR/v4UjUBGfAEblcRx7sFO5cP/lsOgIQewrRa3vgbJTQARoS3qSxUEtySc+XmMLdYj7NzbQn4QFboW9uMgUmROFQHFhEp2tM9fQqPbxt7RsKUq61EgZDtgjHRoYjAnkpWWBstQ/f45SR2N5KMPxV4C9s6cRyTRMHzY90DSaH5Q7sLNoEqOQfo/TteqOI8OTIIukXKfR5B8wnY47Ou6Z6lTrVCt3vaaCC7C8kymJCpQmEe2lTBaMpuzMgKblF3OV+KbuhH1kedLaFohGum/dXPH5S1TpwN5N5fnQvY0KXVqze0mGkw1oOnDhln2+EgqKiDfm+xS29nDbiy7OsWRAQEPtR0Zk/asGH+XF9MMCDDUlQ5wQJCUqhllE7pcl/SjXnSTKKsj5yBxG/4h4wPxOUsX2pLmlbMyzY95kYZ2ezeNZ/dK/QYXHq64hRFLs8L+lzf2KC3rbM4x3e/Vgbg1KTOm/wk42+kLxEEaRh7yrpoqXLaDIz/Ud9qWNz9g4xYdqhIWLkQLYy65IA96MuVVNNquezcYka6gdxD8qLwxwPhkqPJ9racCDu9MH9iwR5xTrqDIMhe5j66kB6TWxA6HN71mjpWO8dAuQeGEL0AsvO5Yq544YbRH3nD5nxkbLqds/5og3MuS9GPir4brJESBFYaAtoCeh6ud6ylQi/mpW8ib9MMgZtLy/gTC078jhxWWyVZDV0lJR/2q5xm6W0BBJs1uQx3caPfxLs1FEHBtwqqZZkKomhFRiNpyv10AdelSEbszuA+5+/ylr/GBCT5D+EPNMYQEFSmKHN/mBwkZeZlaofCZZVIBHoR+n1cNDnANrQp7A/xwr7rk3lx+gs+fIUnX4kK9Hl1zECDS1MnpATpqWVKJSCDVKQmSVJnF+QtbC5WpMfILLAonwB9ENMan0NVbXAmqh9FLHTyENqox203rpixZUWnUEstTkkmw9o4KcNJxLwmO9qS1UjMMK9levLfd2CMKV1Kg8f672mjaPItC45Y85FaffNaH8z/qWwhPCg5tQhR4a0/igikr0GRjpzKXnVK5Y8uiGPAZfLapfSOy945WUrrBYRVWthXHWOO8d0NqkBGNOYoGAnWcJEVwkdCzYi1pCNHpIupKPsxXqKlMMI2I9j3FgzRolSsuoWmhzPLMDJArc5Gp9S16ipS4iNwBCF9Rrs2ejnA5ZKBzN1/BMCpQc9lrVpyPv4hE0IwUs5b0zj/ke8Zy6zkBFkJsdXqRHIP4pLqx1dt8bNRGwYShQE+tKUpfJPYj+7tULK8Su3gpTZZ/hd1DO4U5gHmHFam0i644pqYT/TzVKlwBN4kOOGFYdc5MsSDA2Z+z8xoHASwSR+6VtoLbfkj6qaHH1jKSK4qjw7ZmeMEDc1VPvnm2mGUGhMAg+cBj1RAkZcg68UirWYGYlpPNt/NYv4E6kgd+aRGRdWiDQLNQtQp7RCimtBbEvPDmCBirDrpOUtgLlH9LTjL8INsAtJ0EoufBWaIOp8wvjt9Nfa8JHaiq/L9pxuo/qDPUOR5CuUC0P4s9l9dCdEXplVr6NmviOgdyJktW9j6WN0DFVJcf/cyY15HjAAqF8rrCoMRnRR073QU4BXFJzX0+1mrC23UJz8mQvYMbBe5eEDZxWIIlt7w2RigYvx6BNlj2BXSP2KqbtntQMdWCn/ufvJJqsoEGj9tSKmxNY+6jk53p9bZHQ3cIZ4BonhU9AcKvT+7yiyGhaJrMMkSnoGsTRu4FjiWJPwdSTXYm+odAFhfnahcPP5D8IpWb/32lZ6aCgfbGYB7nsx3SVCaHFKzxomeUB27AEClwRiyVeUgHE5f3ycrCUtwYu5nn+d0aY33yojxrY25QG92PRyeT6Ecpno94Uj95PdMv3xuvPPXT6k01lMGLaZQiE+kzEqdVindgQEU5Hq/CfJwv8roWalaGUV1W4vXvxVex+gvSDlxnfuDzKirpl1WEMJcsq/qKVA5a4lwRS+47goqGCR8Q6D84G8gwntyqonilHJRfm5nvR2Bl14luMGS/bUnrRh6axKiGytTGShEpk7bGOwFhiDIGOaCHujXDgv4LiR7lWRPskTEWyK65q7MumC9ezQNObR6vuluUgNZfzis7yOGRkWFGFwlEZBIIMydRZdJNhW64KDOlgqigiTxAMeO6RlXKb2ZrXKUPcaifAVZMqCYZKxA+tcEYvqbFa/hmQghcib62UIfgQdLFcpavpoaB2WoxHdyrEVxv3kVkAZFhYQUl2YfSOGdv2+z3Yb0YAh/Xsw0gJ9PAq1iJQIOjocdLOW9Imo6NNLutjxk+nqC9gGxSFExuA5MmrZ0j02p4TzLHkRojBtU+bjX2CcQusfZrsI0DPgMRc5MG29cUKlWlg9GUcF6DXPJ7GDzQLFgxY8Z4rnMxlwpQBPZGL19BbSIFZ9xJ4PvkYgY3n0glpQHF9EGq0mbws763p4XTaSU52mBMugehJ40QP96dehQ4oyzx4yYScZlyAwaRtoqSG2OJjcAtWKwZi2rT2xh980aaWo+LBBb/4B1IkK4qdwVpybSdOU1lZ0gD43uCB5RzoSaeIsPVZMo+xIM1SaTvG4TUS5xBeYOXpxMIzdLR6OXKqyjmUb1oPjgiWbK1bhEKcQuwNgQAXCPjrNuBox+UKOPS99ENc8L1sv48Fs+Z6oLR+D75Ioygx2pvanJ5hGb6RvCm7rwferp24oeoqOrsIjxsQwIEyj+aY7feS6sMmWzq4ICXgyKWohYQHq2Ozjx9RvtVdj+FVzsTJEcNANGORXl8SemlZOCBYeRSI6CRnr7i8G4Z1KOLRk0hSM8FTqoMyyR9GGeq57wkWNresK8eqP0+36rYgOziYoY/9xZir4SR4f0I0/xmDsbws59/ipBWMGuyXhyYpp9Ie7zCzCsUobSBb3nCb8gNqQF6/ybAP5HtWP88HFaOU7hconaO7IFB8J6BNKVANaDZiqOcx3OxvO3sTaZ4YWQDmxRseYeXtReGTq4Yg00R+wCHEgMnxZXVuvC5PSWjhyuwUjtv+mXRVx06gLJgpOj8RfX+NNxRil1MNbzO4xLaczpcNv0ZFZvrX1F342M5jPVfYRnlDMO6cE6kCzKcg1Sck/vAPWCyEg1bQ0oN6Or7xTd8YmtgFSImqSQLYEQ7R2u+qet8oCfzMoiZr00PKYIsVsP9VVXqZB9duSaUBFgT7qhuQRg9BGGdPs39Wl/MPX8kRf96kOpvA8St6+zn5BhMzqNw/z5L2APCDMs0EvTwfM7rLfxpSJcqjFEnhQJszFlfJlwrSvfHQ/M541JGyhVMMQGmOyDfVpdBkPMXx6zvuIEhE8paACoqrj6h5OjfvgTt5Zg485VJEUc6kD7SWwUzC+sEqEvgWWQTUn1ZL1E6EtDzdo7vkt308itNHCzADRmXOBvIQcYUoATmrtxI8XU0mf5YEDL4XRXkhZrG9c9AJ7+LoQDQH0pVx/wBnhfdgXvPPlDCeCR/Fz2TDx1e1WOuJIDUv8d4gV59c6uq1n59I4lBxnL1YPjJZ/30fpMbKhTkz1ayi5a6QyFTbHxouzixi5AdNc5IVEmN4tmf4b0kVjNiLu0Ag0UHXYVx3i+USB++s8qSmHRKcqDN0zoE1iG/y/t5PYWYMNh7t92EFWlyL+zBg3evdjPDPcdXrx62e/0Gc0u/sZk1QmFwEtkDtsBDxCnCtlb9ztiDAN3SJuhuGF41apf/GrjCOV7vTNCnE2HoYv5FqtRJEAmP0VR/5PM2hGLMDzC1onsjWADPYaUT3lty4Kv8bh0oB9Pqr4mgrEYNW/uSB6FVVlu41FLCfi17TwUB+i52GT7VhBi4fgByhP4oxvOTEEIBVjOFpJWlvgMT+iJ6ZE5K/pXB80YFA5WdP1qzfY+T18peYbvgDjcsx990yDaRDjVthEaeuCH3Wfdbl9GjGaJzp8KqAXxymAhx19em9DnP0I0NGqWr0srPzAfnnZa73sQJS1x6wBWVOwYCa+P4im+VyrgY9dfu3/6SifYOwSD5rinl7SPCzlx/WgvXASRJ32+Z7z2o+kcK1dfCLmnY59MzXP8HAQEcNrPk/XqJsqcidCd/8nfmoDDhxk1z8uWzCn6jbxhdVl3ep//7Tbn32iVonRWciRcxqmLJb88aKwe9ef0/dHxvSyMa2RZhmxrK+8ZpSVyIgqw7UgVaV3KzvTE8VWcExNfiB2zv0SFJa05MpTONh+ob+1vVj1jH2EPnvE0ls20bbU7LGm6vqGc8UW4AipqUdbZmdUXKE651qy7Q2sKxgvmHy3daaIwLg04uZtmbKRnvfF1622Hoga3Ot+JWZPpo7Ku0wgO5exPD5GKLfN+t/ZsURe00nAe9JRRG3V1L+JT95W/mcbbKwp1DGgFIc6l1nLdzLYCANSZzPjvglxCc5AWYwKEECBdG4cXytIZdkMwlDk4/TzNuc355Tjd7ln7rpW8ndbURstLaRemK5HDmkBcDSkF5ZB09/lVSe/dPSR/nxoHY4aOgI//gPnzgyU0GoCqke/6JmqlZ72JiwINLOSsa3AdNWMFnNUJLsPMJNv162wdml9zkdoRb+dKhsDaKOWPC7GOO7UjLDuDCbP+SaVNSx9YYCZMeC2863AXtdlwi/BRtsOfdhuHVjID5FH5PBjTXQvmy9Tl8W5NOXtSqbD3WAEDzzlY+z9SwfUqTDgWRxz2uMcUszUIgQlViHd99VardjcKjoHydN8FB0InBdxqug9SqeTpDevPV45WCaJAMjKMsGRs3WJbRQaHhWcyYC+pxRkf9FmlxdKPmgQQ/2cm0bvgj6juXsNjZxohb0meS6pqWOitbp5PWOOD2xJAY21uzQgzTiNJ5hD4ANlYwi7DgF99g7agKxUN7rvcG2xXlJU4fCdcQdbtIeE5KDvlAb+ynAga45kLRmeBcrg9xeFJ5Gm13LmGlYIWdS0vawH5YYK0if1chmPiBgLZvWZ43jCVQdB9Tqk4fx/nnyyPHLCJVvLY0HCeu7AwvZ6XHeIQ1XrqMVmlc0mku72iNM4kXMimEnSnaeXkv9lu/34L+Onp9IEVsoNy65UImsGb8r5z8K59QpzG9w3g6ijhgJ8NEti3dQs2vXTfKobZSnmLdhkD3YpWGyZAxK6CrXqCxLZxE+V6xZ8+SY2je0v/FhBsdFbAbSlXBP0/pXYWA85t6SggJk6LCIPcNxNCWDhFqmSfqsBOLsEvHrnHxagxSvfsL8MKfSexG2rNhhDTfw5Tr4rQ63d6Sd+zFN7cdyOOkYMMFFsvFGjf5liQHO6U+XyYuUEnAEZ6mQ1aFAed8j6/Te4S+3Ywu4nDikHFXjFMksQTJFssldFujXBZhVbuupzhDuKJ7oltJ/RnXD6fw7CewxLxutlUpi0tIj3wcA3BSaNE5LlWSo6KnMRro5y1UO6JV92ArJnzL90rXLOihu9sc2XbZOrbSJ4GEeD9RsguJJAFMXiq4CEoTw02CBfxNw1I2Q0gn4f3M01FN10uEO0D/Bfh+xJ8CgBvyZ0k2nHAlWa8vezvYxbFSXQgN7ptqudBQvH41H7JimhLtGEzLh4IthtAtscoxv+zLPNfhv61CgdpTZTpYMYz7YeyycS4XhXxcfXhTTD0fZlPDu6Edmv5wrCB6NGdiEVywyAjoAUFXBJobGAx/zPg5+9HIx8jhkB3Qaq9hnmmLIceOv6l/nRKHUrFUT7BXVXY/ISLCXLchikvdQbA/ZKWBiGGhHtj3Loi6gWglZVLWmU6kzvwOsSZWhf0Tg+0b7R/qyy+Nm9Rdwxj/RzpFRUeeABN2GTgZ6NAoYgq1VxNfx9XHFPzNtlQ1Iy1qxpQh4juwx6KOBkZDX+PquSvWW3jKy6y4gWzJhOCcxR1Nuyyaq1CLWUvDQWkiFl1zYW49bM/s+Soxgx+PsvSkcWNOANMSh1xORaNbXvJ4ExyAgUPyCEDSuh9gyGZ3y/+XBrNNZQnqeh/dl1m5m7lPpZbRwdeMiibzgmZwXmaTtYE5fckZKVPqkqjlllT/cKEBs22M9A6ZVvQMXLyLDAOxm3h6xeYhliSqxZ/T4tdsE1WZwXqB4YpJWOa9ovqOQ/m/U50ON6Xq0xzhUXF17jmLvvtpXJ730RlO6WlvkWu+qxGUwK3wiA3imfXDWS1s4zMGZaQWjMCzb1NCm1HWBgFrC1O9MfGwVbGTpnQxzwvm6NCCYeXajI+7ALdrIYCo3CM+d5C8lOH8kbd4OiqV1PbOH/RbU82SeWrYuH11ryoIdcBHiWaO4bRO5SQv5xsfff7v6af2NsO2kzw2EBeX1smIyBQjOGMs2F+Zi8guSlRqgvohskg+smSNAcgfhug8Fj0v25fFpWzMgt5NmR4YB07Vm+3udmGOuPtqiXVfyyhytZHyQi6U1g2/JD2BI+1P6gv20czwgieNVSPYudLSTdmWrUUrZePYsRl1DYRzeF0C4nyd72HQGx2bRiZb5ZrjoPZ5uAw8AW4/Vzs2KCHqSfstiSEfrJV/3nqc9QqXOZGAjMuF2CDYPdKZ5rcal054rBzhig9TBJa/tVKFFAuGmt/mRssjIhge2EBisMufApMZMSElEM5CRjNl6eS9tWQbuakklmdwcghDqQu6jK7/Wgi20bSrq+hNF7eDCZP8rl5XIT1heS0F50LeHNdxGQmqr6Gigf3d8LCMZpgE6sQC8WXMcG8kfunTs7IgozoGEIb2PV5+5iRFP3ztn1Ij/9dysqE6Hc898S3kOLlzaOscq8OqbDUJzkSO3HBO0MyX4q3If+FWGljHllV6oSPOhfCFQTu6qgXuKXgvtzfTAxU6U+9Oor1j4E2CZjqbcnbItmVOTi3f0wKlZPfaJWsvf+xIsej3bhl5C69TuGOm6FDmlC77hLMCY+nz3EW+5kpMWSHjXMD8ybZgN40SXwnXUFpBYcn//bwez4x1FDQfX1+TM+5J33d0UNHqgRdwR02YHXT4NP6T3ikqoQ09MZ7l4xqy6dVKgLsFr2XnhxDQJXU0n8P1yCwwZBXSr5rjeG5C5OhxZtGSJXl334LBTD0v1crpLzQce451aRVHLiEX7efVi0JyKNK+Vyb+bD4NzmhbE47RSHfSUYOwWCYXQ0bkRpx/PR6DKED6ABsCHeGgdhnVaEC95bk+pjLVupgQIcFjuyjtWHSd8KQMaHSCj4FNlAs6OEijD458/tQgJv/53GlRepHHtBFXO88IQHXzp3HkAT0FiHFxxoM5BUl4m91SjH0n95vKRaQ20zIOz99nbbdxeF97A5paFfjbkzXShT5oO3X7j0ihPyXmgYxHs199fXaO2mA0jljPKUuCFJCLi8Uewt20k4kgNWAsEATgqlf21iNMeBNDyqUf+ruyeStak9jU9LtidvCK0LJFApcxOStgeUNmGeNsDFj0LQ37j4C3ycgLvzmKa6Oa8soQM55e4p89RxMNXPPATMgbgOqGFTVadxRfxtjyYFHHU0OL3wpxVPjqtpHik6epueW8I2l/j6Y1JwT9EY8l7XPK1eXICtTW23QgihZNCxH0WJcd999CUq0OE6jbodVXbdpxybYAJKPqWTBGmNbA5LUOBq02IfhILkeg3M7fmTyy32tFSS/InWWlERWx3Cmb++r47fn7yCZPgrTpJo9GRpbHOoamJk84f9mAKI3rzIDaHhnIeKfQN/yLd012OJSQ91l7W6oOUi0leGhGcn9YDJ/o6bL+pXiw58A2q7jlhRjVdGgOJDZ3nudxFBq+MATI0U5FMN9/eApeRXuBVzCoig8LehIJcSnHzaNSrKwfhcwlsl1c8Td9/LpFZJ+oFaD1UD8QWOKZ66ojycJRZ76YUVRu9XW5ZaYjHrTR0zw+2ou7GtlGqurRLOKHsUMUYXGxP3YO/ZFVxKMe+/hv7iPRyW6dRtOIcu8SDsq7h2I10lwy+qlTj2ciJM+faWzskaVhqMDWcSfeoaJr4XrLPBPIXe8yBtVExGZiXTUno3FDSd00ZYrz27CpfZ5gEcZKGhvDV/Hy3OnZLWtYMSTPjEAI6ey2Q0qU1WK6v5/aQGmdiM7+7GYbLb97RIZzO5JTuDRlFcqZzH61XUytt9on5nSDxhn2Vjhuzp3m2whoErwEv+M5dsmkJHTWZq6m7q67NJenCe8dJattZ2P0sYcBkywC17MiCfML9xUv6CBdv7bd7dP5p0aQ6BF2SHYaVQYGv7t8dV4yDOtxCgBoBQPuDI5ovvRoBvrRRcEdCGps5Zk6b3EnuhZPeglsPb6OFudyTKD51KIVdrgPP38u/uNentWwX+z0arA6NbVy2EK5U04D0SBMPZb1c2P0kcoZtM2o6q+9brocUos21KD8OOOuYFKAItsLENKcFvb4QwrCdiCv459Q1xbEbaLrI5n6yimG4GJTz87QqINCSJVRvdaoq9zgucMA0irPtqOJOc8ghfoLPdpN3rKmgS826TrbI/plgw/OLQ+VqiCcJolKKjsgB9R6Qzt8L/q1j4brvVyFpSJVscH/L0n1KvOShZ+noSEmIXlHFaEQmqyFdGxTLdpIIrUaGA7Km6sT3UwvUWiCFnQIFScX90mJ1z8Y7bNyEXARYk1UaVGB5up1XLAjspaXXL+m1VRsrk9DEz2bhHJ0yUmcfbsbbij5/uWpT0T/9Rr5sZfUVP0RfLiOOuY812/s/OvsdswQCwVx+j6/d6vkw/WDH8OQkhfkbDm5Agd8CzQRrb59iav//E4iDetAulhHAzPNGa5iruAbDDjHiC74/q63Eu+cq94TwAr6Ywc+mkO+4319QXT+eLkJV0FXy4VNwzHXm/1jl/BVz5gI6gFCzxdCX32ABfl4ZpoHsiqhhnGtgYOh4DV+wxUyperamzFeH+Ty2xFgU57SoJg+GkHaC+hSB24VlOKoh2b99meUPYGJ2JoS/yDzeBdzqw7tuDrI6GwJp5LuENPpg9UhEW7GHsMcn5ksJCAQ3kAoXq9E+h5Mj/eaK/QR8ASdc7Q9OrS6Ujw120c6xX++gw/msKJLDuwxz9zB6tbLpwkRMesb1VvFDc6i8gljYdEB5nysfd/NquyJy7bkyALQrmCMyePK1zLOxsWTJUXof4xy8+yCm89cT1UIXePTgTe7kAyxUb6Otb7698pffuZ0mX3dILAospjjilo19vVrndVtYMy/s5HhkLzUppkRChBuWCzety0Ebsme2ViVYURsC0uGxUSkZeAjFlglc53AdSId+aEhf9WGkGwPKd+T3+XxowPVjGXBewQnxtnY95wy/qeqe+gdUBVMxA1LAF/ZBe3SBhbPkm3cyASJgvE8n66YPosGWMQ6krZOmFW/ACOOqcAhNUXr0sljk4OYWdNyEm2kadADjYmzBZJU/PDit18MBSzNujNX75ImW2pC/9/f2mY5/S2WZG9Sp/tgJC8aJO1z/cmU6l2N0Rg0/FBa441S1hFbbOjq4Of1PYf21mSvpEBFBVwVFLaZiS6MxAgkchdsZw/VmCaCZJ1Cs08tiUPWT5zy14d8+IkFUY8j0t2xpl0wu7YOvb1u3vZtKTSmsKY0WdAH2nZYjwLmb1Tzr+oy854Xfh26Rg8EkLr/b1vMCsLrteXudRxrzHs2XgaKSjgewsIpeK5bNohTtQpZ5N2oI2/a+LArl+dsjmMSn4g/oOnyH+7YtS2FntJBuekUjWCw5Wzc1HgLshd+U1CY6lYtBZRnmsBW+8hnMwSJ4nUGUVW4UIeEgC/gFLTg2kQkL9VvzjlWn9irv6XQFO62d8BvuRlcjirUv54f/cgztFZ78+nRBrZk3rkkwyI/1huk7fZ1yfo+1BPpvTQAbFljqeIJz9XV4ptTUoWVA8Y1gyZ4lfVPhhVbyTlqJTaischNYaNVwiO2ZUe3T1+R7iIc3cuGrgFaGH9JiSjVZtna84/DnuQc8T9X1I9ZDSuVf77IFtKaAOHRpH5mcENxnckH+kDENNqrhjjOnSeMGVclBY3FWFPQ9/IKdp8zJNNr4Fa5UCUhVlGDrkFU6Wl8lfUwre2FKExAetETqHuBwcZkq8CCYp74DRTjyNIZUpFT9c6QhdYCuXPZALX5lJhmF5whTVs1vtuEN2QF+fgSFAaEk+j5zbAJzK3OydEqNCb2n8c2IsbUxhgPVRoRXY/gN0TWxcrBVPV4TCgc8j3Dl/ErL4lfmbMEQO+N0zM2ectFVVy27ZdR1KoYlcDwXUUyK1zgvVIYB71cIyOkUA5lQJ5OKARTkqGIWluqYTf01q1QBlkfOSLuGXK0KNDV9246gLFnfbsnphdH/DiL2orAtkEGaANZWEtWWUhf4YVZkVbVNLAV5wJl6iTlYNhNgDnj8jfnHcUK3Q3AMCaJA+9CqEl/FrpXRkRg7sKv+Dm7yFXq2jMEmQ5wZyLF1m+atG1Kibn50umIj1g0jYcd26KSwGCJf+nZGnhWoqsCtWnnDK9AEMrWcKu19SHz2QVdfa6d3B0qjHvy+jYwfx5TOn4Vi5n6XPlFK5c7Qo4oEUPn6gXEMzzqMGaqbDL9DfJ92ggdALKHp5wmDsm5NJ0qKVX3qejoGa9kj2BzLHwK+U00KuVimQyFQ1eWZCAMW9YS5SMkbHHLh1DkTZiIBwMfO7gdAZRHxd+ahweex4s451NZyFMclnxQL13oTH2JLBKNhOeilRu7MHM5WUSw4VGmCLRDInwZOQoS4uZtucX2e6o4nqlitPkqw7Z1ldzdpfMgFrIrzhgSQtR8D9XlvDvGCnxDE4J7P8vtpo20IVKUlYvZf5RjrhmHOJeSDaHPEtpMRTBxRmBZ6bZ2ggN2UBBiJB4/t0wYf/Zth+ytvOvmekBLmrDuLgDNybsT2kX6uNUXHYqaL5heQAME9zUG6NT7RlptsXITOhSwVCRmz4pgiih5yopQPZqbbbparM4BlWvP4sDg70zZbJgg7qcboAzJnguGCBiYU+D7CfylGGl4LB0QBG2qknl2IWuEaVGtIGUS7KYENCpp8HegBsvyNq/LsMCKB3kYJVnzW+XIL+tw7ybjtJQlBQbDhiiEWHwncAVASldYotsi82EAakv31hu5GpJfMoDQDFEDprX5ze/emdTZSYnH1otWMVXQp/G1s0ogWH+AYtg6wdbQ71Pnw/1Izs6kSMwviTC6E7h2egnu8j2JHqTBv/iCrXKajOSDi2e47+Kj0KelNYibfFbvsykE7aJ6T7WPslLDZT+L03xJm5DYRUB2DNqqAJYOfXSqqR2o44a97cvoyR71PyoX0xqz5ONXJfEiQAs9ttzZUOEKUCpE9Dne4TOlcfavHXm9MIp+hlUqVEtDdSBTrS3F1Dgg8yo4hDL4j/6NZKz+CAYUT5pKX/zuEN2PBzEWtCT7wynwq8NxkyNqzfDAJYR1fpwGK9e5FeYaPCkwdG/DtnHpeNirCvi+3vW5ilWN1cpiqU42UUhotcZq4fWA8/1vICeD2dQ3ZG/oSRNETtMndK/e4B/4kTyT069cIwJLC3HrjGF3ODsH/6t1vCEjKVZJgPdci7q7jSGkc8BQLZilNm9N82Gg9veYw/u4VOoEoIdTbH0V89hQvBE7UsOQYIZ+LSXk0ogGet0eoHog7G+XkZAeEYwrJlR7fg8MmLnuZei4QlUhOqtEAbsTpammFzDsBaT/rH+la7S4ylp1R8Iukc9eq8l/2DSWAvOUie31mgXEJFbBvqBwv+Nu4V5L3w2X850XXQwm6C/L4E5FNtJo+RI8MKwattHt/vfmuGDL9jTUBMTPtjas/8dZLr8gjWlmmgTrJ7nppbKlZ+dt/WQRvAQ1vWpThPZRv4WD05nq59WGzuN0b0ZxN+9iSvU48FFkdStfaXSrNuj3Bedkke7rKntxnnFw/eI85b/oxqPDVnfLni8wcw4c9CA5EWJB9LcDL1Tqti2H5WuTm/xLYEcTHDeeFay0EEGg60QmwMiX2t9aoQy5dcvV568Odz1C5AQgNh8mnH+IDIYztFJSF+PTXM9vRnvbAmB1OUwHt+EIBC7VLhEAV0BGzGqlEwY1X8MbbD8I4I1xA1U8FPQFgdgIkPPb65yexfae8pS0L6KprxsiKdlAr71+NK1i2YhCmotfBYi4ZHcLcMkCaYCqbL1gA8pJ/fFZHqp5eGc+8bhu9pyYRvFwlrm3L0K3LFqweyJhur0nbcyisshcyhwk8ii3wxoD1rpnnMJL1KyKqCI3JraeMbMBnGzcFNlTjrpAfFSgyGoJruZAA2Frs2VJwtKCd4TIDJhRKLcLp65OKFiUSEPbK0yLomBLOvenOYN4WqRzyHyqjqj29ah+srcIhLIYOA+Dvv1Xivd6L0zym7cXP4Tenk6mwH+m3R2gBtnvwvDdq36aA24rIrjq9nnTXDx17v1bpvvUV+uaz0TffV5rFVBU4odf+zr+afPAmdNgoRkDazCNSk3rJa3Ckr0tM1I9YamwYNYlrUL2fiGvz35SmBUgfC6/4DkKgiFKABqDcSq0sHGb+rbtkkuc0siLVa8n7NX7xoA3Zb2UyE+8/cIAhxktTs8oTQL1nv3ryUjAmkqbf1vVIr0vEERi2IaV0oHU9g3Cz2HDQiwpB3fmQal9Km8lklO2zfNiu6RRK7jVXRPRDm9b2OBAwn3GDW2QQce8WN7IQN8VbHiRuSCQkJ2TpAxCYMzfeYujY5rO32sSSUuplVJaAyf/bx6GzaJ/3WSWKtAYt5WnMHKjuLEGsxoF8eWkfLRWwyqdmH3o/vro6askCeQNWsSYUyjefMdyFqkl7HFPp9KuDjwLDDC5ElI+OdT19sN0z3OnGkzEr3y9TFPKfVBHcoKKvrbSFXXzJLOfaEvchZyx612V1BDPslY0Dw1XJtBCfiPJReuZ/v7ynEiADKrsOZjrZdhccGr8ULL3+izB8DUz+csv4qWPXMzygVJorGLcBNdA9b7bWKxaN3jw4ZUx+T0X8YC/nxsduBg4Uyf04uf1zaztz+5BwmQ7rCf/84vOOo9eG/7f6l4smA8RXgFY5w5yCVJOxjfLq53tVq2JurPH8ZRTxN/hrt6vgKAmzpXAbKq0xN2AFi48gDDYb6NuYWIBu9gjmE6jGM8g6UIf+wAnoNmZnRohiDnMNRMM6aiM5Ep3Hu1aPI9lkckjQxeKDSX3AHZBW0IsvTLgxiZznzALyLazA3CfRYrSOOdWg4vq9WBpD7ELCr6V1KeDJg4ICj9RNCf2S+8IJhsZtfNxpMrhNiHJ8WwcmnHLNK+9rBSoh1keN8YIE+8E4AeGq76Mon9kq0TuvH/Xz+sMfBVnQBuVTNGjGFK/PSNnJfxdX/r8J5qgFAWKoRiJs7XOloWYieE+8qJ4k32YxmKrOdwJzZOTIX6jyxYctYc8NcW820h7oGp0+xg6UTyju1JEVrKOslEyPbTWfCkpYPIRjf+P9Uc+gD5ISViQPZZFMCNSU+EpsrAxiBsJnlKdSyY+h/kqAFhviCat/lJADRsUrmJVa8aaW5O5H2Rsm+rFmEyZRg8o4XqsHLc+dDaLzmy/3+Ddt79dR9UNcxKolN57uwzJIHWv3D6VzRXzOTuYz7EU05015tzRiONf7s1lv5ry4nxuDDStK4mHyIcrNkw8TSTI4OIBHrH8PtOhlxbFRdneaKY3djmOnKHjEoFKPzVhOdtmpHg1vB/9ZeVN9SPLUoNSgJf8i3aEQJde+3FBlIXBOyC2uoL4wWXf4IyWom7jKy4ontrnTH04yyLDUrmaR+nG+whY4OFu2bmWes51gkA5fCJ2ccxx4rSa5kZUPpz7O1yJjfCNely6cwAEwh+JtkHm5/vAM4x7SCxPgRY6iaLnxS+WuMKEuQ5bxT9IGM8hzszT4Zg0GJAKrorfM67l7zM3ZH2XRh11VlQIvwwhHLTdZbpN2xusZsuJiZFh2m7xpmwmv+9LhbvralYcc98fR61nQKyB7B4tgu2/9ZUpSnpyZ9motFwDL0apghwvS+Zvu8acVYRNk0e4eQvCuSKtAb157uvKteRU4LPjiLhDe9mMo6I4fdkwfYEQwtO6Xd3tfedX1Pw2hRshGj5+ti5fpbpaiwJ97U4qWtre+vlM5bFodTCZ0R2wyJY9IWTdKTYJWQXhuAq4BQjJvdcdrar1WA7FCam3fd+O4iujFIRtlVsuzwvWochNcfnOMbWe5XCXpeN9yKuryaZncPubFTzoklNd+A62xa/KJyfgw2xYR8myyX4pWXhVwoRtTZuTAVHnSM8W2kkMqtX2lQ7aER79ljaj0djl1P6ItNPjKi4VKjKAW5VpdwhrmDKiaLSHlaiZQjDmjciWBNs6ebXZc6xq2texr4ClXIvWZPZo8hM1hN9A/CAkez63yJOCCCZ1wxqt/QycwRGCz33Rsamxl+R69N+eBfPyA8oncJh03VeIbdjVctpHZwwHS9Qc8RMuJFThc2sNhucMym6WBeTKpIEb3rnlV6hIiRNegzw1DRoNlLPOQsz5VX1Wzfm9DDZS8F+AnjTBxPfBkXU+h64OMekLRsbje9vhVDXAuKAUaV1Hd/dSnBuAQBuGg9wF7kgXEVE0PUz6kKn5TlK8AO1VLmBe38afTslyxAMWZnddSCp/CP9vHQI9gw/4yHG7SQMhSFUVsKvgyVN39nXltnzN3fs7EKERcV12XXJBl3Tghct4STbvNWljxy8h8y/j/a3qqKMbu2VkAsb8VsjjbJXXtiY5RfMJ0W0XDnTiQby9kdeQocNTMBTmui5ixgAdTpkTPdgaY5PJN4rmv2xfIvBLoW12TNgddsdKiSInopQFRxFiWcRoD9Azu3lomqH/+K6EYfV0loGmE/U7Kvosy464eAQpMT0QBu529PYEmZEZIAE7mBC5A25lGWtQIszO8gYYxqo6FOvLywedSYGbHXF9lo0h7ieTHx5zLs/EU18F6awehY2eGjRzctv9pU6tC1Nt109V+4uUL7a7WGYPmaTqqCWxEHCrjIUTzH4EmUNa02O2K6/KNA69Zo6I2IR8XxxMiUFZkGLbLijrT/BjotPxdB+IPlDRyeys6J9YuzRMYzCQUgunf3AXK+wdU9Yd0WPf80YAzy48xYPimQP8CwIqnUSRUYzY420NCZr6x4f321Fi8wHeWi+cAlW3MkBHlS5Geugspl56svbmdpR2pC4Itk1P1ukE7zxEQNeMJTVh+cYWF/R22V1hQtAgYAOvgQaKNU0Vj1ALwkMveuYrx/S3GPfZ5I3ZieFXvPcd+KDiESB9F19zSspg5Pc9av+MGfOoX/6DEDTEPhNKHHyY1+air/m+97lUXAOkpEKUJQiQMNfbpuVQMhtRXNHb5u5kWuZGQUY+BGjEhLjHp9zIPzs02cbV/k0h4+NDtTiDstIB6zFLXquL6K+AhXteAZ9K3snQ0sOf1yjtn3u30ZvuOqBdernO6cUWrSbz8k+NDEYNtUHYxrYEN+bO8sqDN/gfbX76tRpqnEH1z4vW8YsD0iPT/eQ6WfR+n6NhpDDZSdDLcBKhogrrtepoJNygTqLCaUnNy6uykuAcvqr2XtBSMaqvxS3IrNmj7s1mX20qHkaOajPUKBjIe5hZ2XZ8YnasoRmKTlL3xLu6crk+9p/osMF5oXlbu2gCYD0Bv5+/Cm1oDurge8XceEXpmG2+AR0dqKx099aILAAfWEMg0+A4vFcuZJf+XIVLkVN2fVk6q9qlS175PZivEB/Nsh/Wd9tM5GiwaK3uoJGR4x00zaRcMAV1fstf1/9S2dZWpleypYL1y4KotE511wTZaVMkjvZ41KyxEBwGX69WdX9QyWJm8rF6YrJ6ge/a65vg9aDgh1S3ZSRMg/Ck/uIMzZHNw5iADKu6krK6o0Pi5tGpS7Gfh2gIms5tOOuiC2ZO0hV1Ki7tSH/rdhEPo/LLJBlFFZf5SSuFbOoWNV9JRfiomfZQAeQ+4/stEw/dYk3O3tsU5fm24covDn9QRVC7jgNrseLOXwLWYdmlZ6rZeGA4R5AHzNpYQa98afVNRywdee76jevqn3ZfiB5bXEH2a0Kra3u3x5risqbYg9pzI8HhpOKh3v4P+zGpxjWFhJoTy2cDm9+A+UpGuKTHTiReXSd8j8B/SATJMLh0ItjCzPc4HAYfDHaUMyBAl8q+9x9bxJzkFkJCC3L+3qJfsdYjHxEzuKS8Ip9YOGCO4UnkBZwz2GVooH8nOQV4L73Wcoxgvej6N0EMAEFXxHd1EN7bmryj7AUoTxhVbfeRwxbkFGFsuhHTB0b4T9Mdcb5AC896vuGNLYrgBRxhA0BS1FoIQUhhCgyWaLCwKmVlMVcVDBlIR93aHQwn7FYK//6hF47ZBlGjNoRG1JHOfed/SUf4N+L/XrXMRzzXFDFzUPenIAhGfu8SQWDdTcOfZNCMwCJcH4vrweFMpVesKne7W1HFTJzyqzbOGKSZNnOP/0f0P01S3UTYWG0em5KD4/ZNJ0z60HC5sINlMx7wDM0gYJs3xelY2usQJ9m6oHaCfgmfBhcuSQs2YPIZyll0nXUiVk4fUBkzN0xW4dL9Oz4ZMIszgbfHS7/OuWrJR4+1BKZHekr5mksKdHnSkGbBn3ldjsrcCa8x5F8EFFzdI+r8E7i/NFy+QvO3rD0WYs7zsfVqqihPYqP6GsBsF3sv4EVsmLLmrpEP8AZw0S33FUagVBPmI/4+BdqBaXW3r9WfUJNusXtjJ6uLPn0ncxEshvmIOC/t0I6fUKVOLxO0d3B9Kt9dJTCKA+yZ2eWbK74ixkoVWVfvUApRaWD6daeqpvpUyHAlLLgwEWiai0YhxH8ZrkFIoyvz1Bd0PYU5ezua5/SYKaonuSU0nkFqyqmh1FP6PD9z3b1qClqplGjeYLYcki2s+iF9RbiqeT4XWcKjTGDTDy6MugvYuxSYZwyRdkVpxaITaOeIFk3S0oho6QfhFKHZJX4vXlnAwDN7mIQ4WfBfZqE2fzFTobpM85xJOGQwx105AwHuYOileRuIcVUNE5+sfT6t505OEazl6ebamdtxk8Ukr6bPuTEI0Do06QspZGl3C+b7aMVdLK/HN3YALibdPq29tteggFojdVBatGQ3w/F8k5zPmTWa1qaqCEUG0POuA5yH2DwO+pXwkVNeI1hHKdgAeWZh04KvJcta8CvNm30yGP76jBf9pe+PGEoCl9k3KY3ntD2+LxmU/AaJB6Tnl9WVxGFzclTP+T+iUV0zSf95pbE01TADZyL2ieSRtJB/I584bdYw/djV8p2kFXGQMgcbxeGrXscXnGWN5epTYVQ9y0IWhBajhV9r6M+46QvoeK0uHvWShYB1e3xqsgblnnCvBUWEDXWtWTXcQ12f3vxFTWXWS3eE2BZON9aSF5syYLevQVhtSiJYoy787tP1/+teQytEnMFNqmb9ifJH+FfNi8IK3Bgn/aAyzeJRCOJKdIm7+IvKNXvuHVFWvySO68P79+9oR8RUm2ifsD71SCxuxRV0U4SmLsu9jyzGM4p04OTcANDoaGfdDzz2XiA+lIHglepneP8hr74+IwhMEqI/j263gKKejeZKqtCXSqs3RBfhtpCTcSEhTuniuPkIxX9PzRkw/kIT18LPQFXx32AG5TvEulkZ0oJ0iikX0ofWHS0wL4T7S1wWvH79JDd1rLBJsWRDHhSii9cj2Kn/oNK0Qf22t97rE3sK15Bqyk4a2ux2elhaKeGlPOp1YYvtlBMCNPHkjTWD/Ipsa7UuKIA+O5ECl1iMJ49NfywahRqa//yeyJbEu29MTupRRCfnAwEiZGOp6MBh8JiDaG0Q30aLCn5SQeDRP/YU9TqVs6pQ7yWa38Zdu1HLrAHw9Rjf61s9ybBfL8PW3LYEVVvzZAiw2OUoH7eWBMH+e9zlVbGThEc7uY2tL3dyqg0tEhI/88jMY2k0OjMn2JwMEOaeN/oh5sVj5UJmlcew4HtHgiXUdPUVbJXffbrblskawDuDZssHEZ+KCPMgopxsIAGyF8MvIWubgIILsVI58V47Y/ca9k31yUYbbQgiRDEN9Jp2pd1dO7x5s8n7RmCIKSmWaI2Xm4NYSaz3C5TSMXVTeJW53H8zhEXkUcivWIIXpSu6JudXI07zJ8Xxw1S8OC6j6zP3qRTi8qPMnYdwqUu7bax5IbgPoRRR3tDLJKfgOS3jF32JT6BaEgmKplIX8MZ+VFMBYGhw/a3MOoWffrraXhoVyr41IT3i9AB7tXKkboAUZJzWec8ZYzN8ebnrJGcU1OUY+FDye6fWsaHTLIpo9DSlbE+7+rNQxc+Jw6NBem1x4WLVCWjvnDkMWuOStO6GvJHNwtLIq9PtOuKH63cWm0MEq59OXb7pd8v9NciH+I3v55ls1mKxzq+8bE1Gvj/c9nTB/6ygifHIyirt4mT7TT7vF2y00m0GJKhT2BPFDEfwaYEG3aq1RZPK7GX4aFnjzGRgmE/v+0Uu8GNW3Cws7LnV8em6nKRYqQrnVrfySkF82Sxzpjl5Q+UNOHaR/S+nqcv8z+2ajirDMg7tNKk+TkAJJLdWk4PP+af1TOFAgOg5zDu4hLOlIYywX3n8HfxSWA1I+fzhj3zHVx9yEJYbhHqMTxSXvbQezQquh9kKwALJkEC9Q1lbRyZPPyZHgAg/CLPe1PISQHpgssVoD2X3AfjrBG3++DLTk3Ib5it4xJvrQisy+oNs+eRHqwFt4gs5AaW0u6RBhuoV2CfKLzX1XBOXfoPOf45G3FuZTPPGtOvSCMWbnfJ1WySweOY+MluZOWX1+u0WAeBcbm5hpYUdlK6ltA7Su3xb6D5W9JO1gANX+d+60yHCXzg8o+68/RqRIA9yYpzlt4i+W7ta0PHtx77qkNnBO/FDeM9WB310YMdjsG6sGoC9kaM0ZLRue9FYu3lej8G58ktTpVhROTjxVqW7+XcnutiF9tgdNjMi1woA2prhcmsZLsuYRUaQrt32cUnlu6oyCD5g+F6tb6dos9CwB2gOrM3Y1qVzmSisjnHZ1e4L5TIZ9zLTYMQunzOTp9iSCzwfxJXM93/GZ7QHzLPEGnduagdcQFi56SLbr5fsy3R+l2JlbdALZv8odPvMmMFZbgnyqvJjmsMsvSpiHsdKk3ZNavGVb2y9SsIgAm2pk9IyPIXVb8/gTaT69sqE5OoXHeoTJ9REdXPlxABR49wjRsZAdTSlvWj2WYAi2NDaRlxHLCukP61cAcz40iXBu231fNSOdY8fuSa6llhAXmPg3xDdsqtf5vfzajTmSEwYaxsqyEf91vGH9aGrDKV17CMiQ42c6aVdGncBrylZEtbtxarY+zGz9Oqrwpaq+S/EXEFgYhYO4v0+NCtyt0tvrrY7vbm1ZcKyNhEK6W9nd+4jVgONQfslb3g5ahT9Yb84NkNXY59rjcjJeyueBR3sEgaVuOUrJUaKbJLfkuRQelDPVdOKSxp3aD7qVOQQVs1peAmMWCUW+2TaCJAgf5Qvsz3Cd2X8FbWihfhUobSV8PgjQwgvn8/+cPbPznKiaBB4Q1fcg8w3IzcmqGH6ORPhWxS4VY9aQ4L7AktUPjMcBPZ6UBGAsM82xPX0TxfPWacuCJxzjCp75QbaXIFlJ2ZIru7IxKALd1/RcUMO+TX9r6grx1+IfHXl68ofIgLNUtxUMY3fsTwtcj7WdJAmbAyHmpXfg6U1EJZin3xwEmSUgIh0v078e2WEgVJ5+A9Hcb62xLvTgv6cJwdZMYlfp12KBs90qfKUMbnmohV2lN4i08iFPCkv168mW8Oyv1I0JZdhED63qLb+UtjOMR4urcTapwYAYjQ0iM4j3ibobW+vKgplpMwLCMeZ7nudc2R8ZpwbNwNoKsntRdQNBnxENj7mM7z2bJknE6Vq+2BxNcJqqje4giXsmECp8WxtaF+DgwakBm5glFDjA1UFAVujSNurrrKS1BmelH6oM8JanyTa58ox7eXzv9qmE2LwO2XWUaYKVoQ6V3gQbfaFETOYDbCNKmckn3nmAN4r36mrqRL9nFSHZSOUm5UlWjjfp9rUHdyRub7WaQeoB64XwuTCY/iGtMRgk9XWFjSxsFIbxJz2GXT0YGT4yo4ndazWlWELh23lfbVkpqeatdt0wV8PDAg17lI009WeOtSqoOttV+xbmY+50GFUYarfdmOx92SW//Vq0tMB/1b9tttVWUsX/Q3fwAfM++OoA+zeyCYOjPFtNFGi84WFyUcXJXWoVi9XcO/5tdesmg8pJlKKQWzAwxoatTzx+i+IWvdCxnEV+aYV83R3oR4syGf2BosscLNiHstvZqVsy+xo7Kv1CRaOBIl4J1iwV08PT9GyWHtwucC6tn/Cdz1h4GfdjUFgoDRpC/2qJAeCUR2uHNne3U117R5MIc/KUngxcExHh53pnDUOt1l+gOxcOxT7C5WoN7ibV6p0N3Fm3pYNV/WOD2vHqbMjFXNedd9EDwkbP+ZCzpZ49PuIyR2RKJ/VJ/OBU3nxk8YuCUqLt3IeBqUXZDCevpBk5Hg3KvQQ0bm4sW5yid69Gjf+HiSYEAwzdqtRyXrCiyWZgA3QTnBdeptd9lugzMNi0B4Y8Ka4MXXj3RKvYXRE9BMX6KmczeyVjtD4QvLSi95DmNdJZhpgiwvJho4LwNwVX1ANkYdMc1C1PzvYerbSxYoH9pLOSPo5t1z7Nf7Mq+/kkI9bsg7lpAviOu4jlGPnc1XUPBoZRz2ryl8eVbm4Cc4fDaM83wkMo0HjNwEXkkMtGH1srEQHRn1DBLv2ZNnCV5/C4bPbNCInF4I+XFdo9LDno7VP2hirfNitHe6j7Y8BkMDwIddm39wGag3htsA7z36BPlH3gAPX+HrAWX4JGViGqK1JYpkkOQBfg95lyQ7TI6ScRqJ+ncMGtKv4hGimuVUcwrlDNO2cMYf47r3++bmbQDJ1KfQtTRODJwmdqc/Caxr0JIdK7Gkv62xEdNZOK0C2kdVDnmz9sulFrCdo3qYJ17S+P4ceAVUkpz7wm3rc4GOFNmu0D9iqr3Z/6kylOuw7hBfctg0ZI3Xc0ds4zHzWxvU2xmBXKshIUOEp2HMjfbC56UUUV3g0+V4YIpZ//9aUNO2V/I6zOhZQArtJpb40RTV2/E0LCJrImcJd8zutLeJ9mLFZ1okW+dJmLIcEsC4nC3MB0LlRy3qLAjkBbbvwsxKWGH6kfdnDN84p3x6UJyd5Fa6kzoqe835ZyDqpOD1Xy+n4dklTKCe94m1HThTnuaWNUswMFLV4iTitiCsI8kyvJP9k5LD3YHIc8uwV2gnRuK+Rqj8Ek52//8dT8BWwjx3FnfAq9W/7IuFiTJMzyCuMUvBE1ApCF7VLpeLmDdF0Aqdku7q6Lrtjtd7O4UhbA1UvVSUezcfqAPSHwxlxtZ2xDkPAjGWyYzvUvm24tLUnAlepqfr2ybTjaWtz5DE6md2MK0c09C14MJ/4x+z26m/wdyI8goYUE8f5Aw+zZ9OBxXvCcSYBeO14ppAanleqqs34aK9Qp69FgY5MddDt075zvM0OmxaSW+Dv/zOZpd9Edoe5kx2md0HtSUjuDNuIoHBA5jFI+K932CjRm/8l2sfxU7Ncu8+LaiO9T5pjDjXK1Zsf90lMcXXwb/lHiSDF4+4FVMpjc5OIYPV+QPD3lKVXACWafU0Mundg0zeROQCLGKRXmsHr3LK9l17bx+1KUd7XBD65TVFhVII8VUyFaw42NM6aAxWzyyPu8f1xBUA3Waw0Ma2RM3/NQRYk/5bqMlVlGOIaR/AMTsrZUjtYAK1+KQuH5+3KhFsj5xep8JB7PIGMnjWK9KlDneUu9qDyNNRcMi4KPd9QgPEnxyhuQlLcDJ03o66CKmes1FbXZAt4Y0AtsB/P4ZfALu6AoCE+fW/MYwml3yUewoiLTFaI8gSdRML1oRMTpwGeCMrbYwzuHD4BMZRJoDibUB8xt3EGBV4P/+KbXcuXkqPKjGsW5bDv4vncPDGtJpLQCAn5/uiFebjN8oyB8dZSIqCOCSBQHGiYozO9Fux/53wLdD9pErBn/5q5Zxom94gOA18lshqvoovobIgjU/DF2EL64uEwwjpm2vim71YeQG/QkegBRair4WPkKOAskU1sBQtuF4RUsu1WIwjNmKNUA5pBJXeyHAJWsJu6kVxCHc7AXIdSUdxPBeHnpSgcrGq4ZGlXSlyQ2pPCGkos852u/bWnECRrIxS0CfEQGy7r9bj6EppgYj1zUplgoyC7xvZoV9kKdRaML/uhF56K3+25Vrgq0Lt5HkKmxesYnvQ4nj7+T51pIwSF1GWFxOG7sF7Q4J/HRqQ/HFpgstE2ohd+YmAdS9X2iDXnhJqAbzzQUX8aJxnaCADmF6khqhIRh7IfvyZ3YJ5B3IroVABlGM2S4tPb9f6N0INmMZauf9WfS7/vx/lGTjAJD8GWek5TuhoBdMsjld3JsZ1S5oPyYg8/IPxNReX6Hf5Uuj2n+BNX1QII2xyZrM3o/4CwAUih0GXQihA6GpwB/qrwqy/WHSMfyF32f6zme3Bfhqv5whPyOf1mpbcAkedRouGXtNqJt7Ha+D44bY4J/x9nI3uXXrI4uqKhEjZo16xhziUuFyaBVbLMumQBitFivqzBLlK+BzEd58qtYffey4luwPKpku9CUr7K8lPCJ/Kb3x54qPj8gbLF0u1Z+HMU6hFRly/Kh5TXYsrvenglX47U6OAndXY3v5D/Wg5Fx5wd7KlIFBsf0kgnc4UOleXPavyRbVDwm+Oc0Vhf1+GmMQiaSWCjjMp2PblaD0nC5qjFGq2jJf/0HuPra0t9qenFI50xl6uPLymX53nsoO182yzuYE6vLva2ObP+B2O4KDOBeO+i+2pSdqdP43xK2ikgmieM1QGEpf+a0CXS/HRpocbMRNBKf0yHnOQiSoXHmDo0Z8BS6zgESQ2qQjF02UmxX+T2CZB/0bBCPXXYTZOpIYp8Ta+KNTDmtZsTGU6nTSHSa+jjnJ9C06bzgTWRbNRPGRTTsWU6NTNT8zm3WrI07NthLFrymfgCm1EcEkyyH3EVSJt4r5750iWKgxcxCIx9m+/Q8CcEc8A3pSUkcTXWodJQtp1LK9PpOGLOynHUaY8qM9fooDJbFXhqMpn3iyeGQ0z4HvkIbyUbAE6fRySA9knESJ2DHSCmhEHWST/XZC60lbxR1WCBh1POF2fjFHFOSGJDhls5TKjJY7IE7K9sP+gKUJVOoWOEOjnqboR3MQGrEyejJo8q0EJAJ/E2MJAOJBg4Otb+dAwrtgPq35EITpB7ZPOacrx+6GMnEkKIguOGdW8yhDqRYgFbyHOiAPkeINzefc+3nRuAkw0CrUpJ+Xsvu4ktXpDmc5cVjxLbSC/2EI+S+pmWSyRELVnI4YxnLZ1ClYZSest3ZRsR/zjpZAaJLl1qDVSDCJq/kyU+8v6lD/AuDlyOHP+DN/Ckn6Co3Gbrnuj9ButWFnsFMrqJu4sQcJLt70IUK3Fk658HlicW08Hx30cjHz+gfOG9JCjRv/x0BLJRh2anbxeICE+J66uziEhiEvrngv1NBE6ThqJdZX06m/WGv8ubAkYEvLAdrm7yxiQas/ryVzTvEsCBfwe5TQP2N22AUWzuP7B5aAthqvnpwHajL/kjT8FWevqBwzoCyWfS8Mf1k5SCpR5JD+H8ZXDXTuTfVzX/00vfbQ3D13bKoUyB50qlo9aG8g91EFXDKx8+/kb4Ya2uDEsITir6QoqbavVmQKBHPr8xVnaBIJR/Of4ckBxeRhGpU5oSY2u+TrnW2eacOXHqdpuEmPTv6Wje0PaqzgmeV4iIjiLbfNInYW6d5SsfR/6jl0cZGr8iYZ++wa1A2opt1FNGrOB6fxy0Xpvn3pHZyHSoTYjeyaVpyRSLmaduUGVFt2Ak3iJ0bjzZAhG1me7gbGPVyt+rhkNHaFf0vukALtDdsAB2YsNgInFD88jxb/5/uJIFm4+JP6m9jCk0620lDeYqK+A7DHPKTYEKkznCpNv6R9DeTwp+rmyBr2WYBrrQdUOESHSRC7/x3WotymxT7cLiPvkgSlMtOHYdYLmiC2Ik+11FpCokK1mZ1CDrwgCn7w2Kxqc4BAqk+yRYgbKqX8NHJEKPIll2T5xQLOIkXJE7jVPhesGswwPGHg1wDkslmmsUYsLCgKa89V72e74fNooTAyijZrhhsymA2/xA7tiPdqDAjT8WXiiKuzgwsTxT+U15akUsKYkoamb9f+0hbOq5K157PbGyhoFQfw/4S10UxyJKK0zds4NJNVzhm7qyjkBSBON7LCM0JpX6ZDC8zeIa31E/oyY7pl5ZH+xK8UbMzqA6NAa+/zxuyeO3MbjM98gb+suJqJriSjHU+clNUfXH14eEmIra4KvocyAN29C2gdnQzezar3RnbKyMc4hmLpDij/gzqAiJNT11Jao2kztFu4Bnf4ZLt0ikoYjJcF+Xobjwjc3qNmkf0uNmQVOPr4q2leRdMQV+Lvg3XX4uiqkkzoVLzZ78t6Yv+5TO5ZxfqVFgTuIDGa/05d9zbBDB80GAYjXSA/ELhRSA4a+/ccfM44dDCdtK7OlLAEnkVW4abTNymzCv7ODqXO4XxeFCE5boEim27lzC+mHlcHYimkMh6HghZaMURjmcY5QLKFxYuz0DM12Z00AepPAbBFqhdUg/uQhn3q3QBJ+RDB8Z7lNGJqkphuBhYkGimkAcO2wZ2WuV5bVT8YBsStAJON2QlZk0cJTrUQXUiNqgS0c/qCA+rcG7emXYP/QRlB2C86LObzy9o0U4C1fQi9BdC0R2jT2pdvZiRROGon5lmDjNJPErYWe2DWCgQ/5XqPRLvJAZPyYcJFFbRxvAkxj0K/02UMKgSKj1v+idyxdlSALXbvySbkOteqUrFwfREcxr6J06i90FR/AoiSwWcYSD775mNTOr6Gy8tcWtqKJb+iX/eBZcOHGJevGnEDrLXG19j/sKMe0PXbg2M3eUVbeA8mhWqu35QT6Doat52PvAiYapSurm4RCWDeOkMazf8hZciaga91kKTBuUgqQ5ONu6pBGn+yhzhlowxm9g2aj7HgLcSraj2C5nuXOvdZknX7u93U3krrKYdhL5Cb0nJlud7X5Gzvrh1Xw6iMYk9A4wB/iX0EfpgA62HWLcQoNz7YTVQUsnt9rq/bL6tkda6nmGwK3gMH3X3sF3UpmwF3HTIAQz68nHk+EyV31m51HWUK6APZ3+G01Wt2UMz7floDbGNL0xG6Ql3kLTxR4/6FqMqamfYqSiGar2BGAOzFAKDQpCtuRWVa7ThN04hnam7O8CeLIC58TfObF0uvuCsBl0fPmeQcaRT2M1GmA7CWNZmxjo/1UMgJhBqwyihoRi5KgtUfqS1KnmwP0SdwcysAYlVr6/c2j9h/QBiAigzJsE3REunrBUA+MvPdHfhx+/sjM3UXEe36yyUaPAVmtXUTxmrZA0LoxZYy605o4bqQUvqKGdga1RjzqsusXMK/i+umhtGkR+jibV0cjgey4uw2D3zStsWWPm735eDnxjZe/IVxOzsD3ZiGeAgxkKjt6mCSq25OjTcN30gjLrlMwMKKOnjKtoUyOeYhXGuSY7DpVS0uxzUcbK/3COjouWn5gDIPiL1zGZ8AwVq1kWceXwy3BEV5edSei33UuoXP7rNs4QOR4Hi3hNXl94ABKIdllKp+Tk4hePH3t0e2lrSJO9FHNV3Vf+k04QOzg8mjIMT9gWTsEtk7i/m8sEp5/EdMFsOf2slB0CyStf8NMR5GGtunLYjgqFXoSr0si2aU0ZHY5TWRXQzwl/Lii3rG2ebI2iwp+QWe7Ud9po75wMJPJ9PO8mbXuea2Hr/VAjneMHWzhWMaaR7asQCHUqsgJPllYvghJqM19ii8WXx0YS/+c4FThog/1rb3cCuL68hYjuDNZ88U+G3+uYKcokQ39A9BOfPuYqoJLpT0ff6WKADYCPE54lUe7KhWwLMoszkFgw9LFim/XEDk83elNfLJ7p+gfutZlbNAyHZqYYwojX3Xw5xngMkQFCmnuUMNyFFHpaiwT6d+zxBjvKOXndjmEXIRugoNj2quM6Hk8imzxeglUl9gSp0Nqe9UpxV/I64BGDTbVTrRf8TcQwz6J6kMwl9af5uhn2aTKjEEPGHjhrRglhJknlfFWQX5RrQOJZWTf9b0acrZVZKnmjmTA+nKhT5eyKwT6c19zFdT3m+UnDt2NNjw9MaWUrPiaOuouoTFcP8V9wKXTDzOtSLaJPGWdQEXaujNt11q1MIXSXPTqCHO9lRg8Ws/KILw8DD3kK1xTsdOu2oWUOuD8zwRFc3GKAKnrgeCLzlu8wBhXZcovtCT64NYonrA05WaD8ijZcIbGfpNy+fT/jPukmznS75ieeUrfH1vWndOAR9UJCpQ3RVEIrB0g/5QXt7qo6MQkRdTLNsHssNEqVxVMWfHFB3lhFoz55s1c0m7FDzdR0/5UP2ijOlC1N14fL+RNOo1AKGsFNrGNkGE8/l0Mwkkp6QKgOOhGHNn1Bou4YZcLBQYbWDD8rKmm4BslUfMvIKXnGedr6WS3qI4dFyRQeeeq9OrYDNyY86FVPgSNtMNyIyVAkDZwyodLEzZ7FvDWe0W8st0iFyBJUNAegCDicUz+u/BzZL0ZvrS3VLI05iU7DvgtlxH+au1Cx0TUt0+ouF3oKAxUEadai4qTKIqp4iD6AfnoayyRCb+VeycBSI1J6G01w5awPYVX+Cd7FwtY3aSLCs8JUptquVgkWyAagHQj/+s1i3iGgddKcM1Apva5CZP1ky3PFyebrg2isFPeKE75UfFjUM922ND4EkZRrMRjq15WOh1purlcGzY8Xx9qMeTbbM9G//R0FB1T77V0iSHreR8ZuPktiMtEH4NBcVWKKMfaAHfpVo63Yf0vYvuHQU8QGF9DrwJcUI5nhzmvmnX7yz592klJ9X1CQ/YwEvwxfUhKPhhDFvziahPZUVZEGKAP4xhDiGuzz6tJFZ42Vb3i+L68mdp38xd2OAgi1A5SkORapMcdcDCLYKn2SlwhBjRbEOLAlfzAdZj2pOhPfsvFnls/PqahxeuE2PifxbBAX2q0PziHA1T6pWSpQGk8kTYAr6k7+Jtz86iniYauycJd2HkNLDyZN97n99sKw8n8l4ImiK0+oEnJZM9y+Q6HYqyLxbKWkiDq/MoYdxEpgMzMMEiHcyu4hgcfWAyC6DRWEi1a7ZVyQrttpRtB09gEmZp76IMJYpVKLbu2cchNh3GK+HZSvtKhHKQK5afKHMb62Vzzq7WDvrTuKxzGikIh5SRxXApBFnlvp/t1w5YL1/gN7vn6W37GWkgrQyg2TfdDNRq9tZwu2UDINfInvfOFHeMRG8AoHjhOvw7v1I2zNii4SzHC4u/FAh6K/PdFxTXZP1QI1BIOWUkBuZARMqLdiIrCf9/ltFjqjTjHjt27RpD9lXWEDHd5IDJb6aa2mf/2h/W7FqmTfYCuYhQ4h85QIHnWRX43BHGC+ZZGn/tT/8ZbRI1YAvPR7wbdS3I0nPDqR1M8H+BdneRF4j3dv/R2iD/5/jYC2yesQUIjGY+bPpRK4hMNnuxtIIfJxorzEI3CYy7Vpg6ixitdNq9vHdjBjAa2hTlO+gv2jPMcquOiR7oSedQxKlfrG5MoK8Om7A2ICiNqYYD5ftlxFQwkw18mauAFQ3Qq8NhM2oHvQMoUDuhfR+O2ogX8FLbH1lSl885Ms2xWZkaFBbtn8nO8VCgfjJguw4qoG29ji5gT3n1SCc15iZQvRYH7a4WrFcplyidhNLoUPE3fyuj8w3CPg4vx1+QVnFdMIq9/ND1KxxQexii1b/sO8N43DbzM/LnSr5ibssReHYs+TmWuABb9GVHUrlfuQYR36dxgLcbk6SkjiVGyo7Um/n0z/RQwhKTH7IuAywBemhUaGBFOJiVFth+nTb+xBcNQ9fY/Ec9XW5PZ0nLJA56/nxQJNxzGOCgDLiqq9FlNYKGGMm7KrHAHB8AYusMpuvjnC+Hf8kHZlC96955qfuZfkCxkxSnjy9Todvtv2xE8jyQGIYEQfmGBZf+lG2+MatvIpQxxJr4mcJM9fi2+l1OoTbnel9xgs6YQg7waZG/V2871zr9OEyz6ysQqDPi6DlX/WCgLqIq8ZKE758tgZjmqzYVpMtzTgrf6a7E9PhJzwH0wN7ujoi2Qdd62b0XQpKr2ynDMuxxLyxoEFKgjk9EoHw3YfGK+9Paf/lSDvl1cCG9r/HVPIO9eE3OQk/GdP2mMqloQcY7GZOg8pZF6L/3fEvM67rTNUqgs+tHwi94BFg1fksJmEpeKZOgEb6IRqWHcPdi9ePLckJUbxQMk+RmVoeSjpXWm3W3InsMUu4HfIAtwkSGTwRdUaguyJDGyFkeF4YC26eMZieeDT0pbhsJbL/aZFLLSiCPkWe28ZeMO+9WBKOdfuaiP9MDcE+Pp62SvhhH16KPd66Qkh8CZQM2vRXmAeMYjaQsmJM65pGzk8eyAUNZxVUYA63+S28QlET62AjsZ5s6qagZYGk+Vm8S+oVgyNrSxYxBsTTRnFpFDzG8Q2F8JoEPHAIGJcns3vFRNBb6i7bBvHScKdNmUDzBBQ76ruNv2bfqefCt1F0+0XTSWM3rWRXfO/VfhCJNlSO7sKtX9kINrdl3fE6kv0SC/kpj8kVUHHSQTcpwkK6BFGSrveSsoAKDgGiZgyXYz+CpQ2kFp/IAZAVCtbqcwC26QOJT8hxe3Jl/SUVbWaWywNqH3XlYhooiKIYiFRSNcmtelots4rbPVRCZnNTAsjUcPjs2SxW4nm6UNzDYuC5ufMVMj07zNsmzxbyaz/Cm4SbVIlGFVCthSR+/NJEZONJ6IrVM407aGcSv8eFP//0qU8L5Gz9Pm6sUXqm9rPdyZ9fp1dA6dlCw6XcN/yFl08SYWsCuHuy84+OGcTjozm6eazFWebGvgb6CX1hNHfRUk+pst+c9ES+v1BZjURp9WhSxGFF1aI8IGzN2llBOiwBVBhlgYUwa2nxn8eWhMuwFxuZl9PVet1ubH9Cgn4EqIPfmeXPLEtwaCbZYm/bGcZ9hLnfPiFelUsW7Z6GAuJSHhhFuLaHO2cOtcKRsUAou5M4YODHiILB9N94BL9Dccd9tvxHTEbtfgQneFUgG3RLlRavlHEHwPNE7aPsXGRCmGnXDR4eoyG5dHudbfL47VvlAT9DyC7iNNhP7rrohpmG0880/oDxXKWzPfMt9ARJWyMjWK4l+3mzkCrXpi30T4JDSm+FctQnuRhqKdwaTlvQQpZSewFidJKeWX9vyTt5rEGOLCpsNJxiMtwc3oU150e+3/TI9G2fZ8DjHyDPkVV53L1Qe21BPPIidmkrudGAqk7N7hizNDBJmx4Na8RupPy2WjHuHf6KJ46USsCnCDecv15dZ4cjvabfIoaQsUAPozghGfX+q4xajCByO6t9eUsOq0pj6tdyj/ILm3ZFhCF9hVd2AJ6SA/kvJxtLEUNiDraMU8kRlvNrL4ZbaunlW+9kZrwah+/NSGj/n+N1cznMO1LoZ2L5SXgVXH0/armhmCDm24yrB3oVhRY06CjH8k4bl2fwX7EAyqYcuPnfNURsJAVbTutpNVDVhJqcWdfsmhuxQbm54pS1RdX8VCp6UZQ7agFlH4yc9Ypm6oZRdWr9ts6M/FRZXSJDX7V/By8DPhg/Eguo2sz1WrrNItmlQaCPh5R5YkJ5h5Sgo+8WvLIyC7sw3zsPdw2L0Q3UEihtQynP5Fq7mSQvR+LEvccCSg90bOUna2R9rszTO34Mqml29wgrHfdCXCFlOix1s/cZ6j5e2k8WCGTOcIH+ydopHp9emA2N2W7dkoWb0gALiGSu2Warhy87RkgLPyNX88+i+LtpFwNUMb4vm4WDd83vtDWEB3w8lW1X6wS8qoiKwQ17SvPCmFNGOwdvyprtlVvvJ/cEN4EaEjNOEZmZ+2iSNm1GUw0QqmqXOXakZJyYu49xzSGJd/B9t4UtE936ImvwIDCssx19Twq5ajOukHbFh6YQy+x5Jlxsr2nhVa2RO0H0Ogjjmi93Kgz0QTLCi2HVNnJlmI+xHJkCWbgtA6L0MA0UlLTo7cbdwn2ndS3vft6KwY5Ab6OiP51dpkqg0Bzy9bUW8FLybWxswT+1fSnrXAlVyI2mz23aoN5Q/AJGq1T6pFHK7m2Osm+Jnv9As4toU/HixUfkhoG+JSgyU3bQkGnv3W0LpKtYssiYOsoJQb+7FM0bFFuqjxTtmSkvjN85blgU+EhPncezAigVk5G7tZmtKdwEovC/sNZvBnU1qZAwcTSqgELmM3aRR4IoJpKJq75LLDapeXrwWP7fmb/GJPw3F43DVhmgF09MEoiClSLIjsdRV6im1swmR6e4AkjlpmRmqt7w2Hc2MPpYVcS+z0NfsV2fHOYlgFmU6dNJhjpXL1orqjkFBD4ssQim2IyKAdhaL9p2cXl/me0ZLgyWYcq70lnvf3CmrdTYd+HaAb3HG+J9OR/sow42ddDkFCja421f1/3DgyCd9kjme0BeDU4iRctwyMXCsYcOvMhn/5xzkPBpJSr1kpB9LIfq+Lr//hs9khBww5J9kxiFxMsbBMId1KdSB4Hplt+F4RKn7WFZ3cm6Z1XY1W+h/R4QTipDGUzovfcZ2pypu4uxrVyZlRhh7/ql/wZ5l+FMHK4a6e4IEoHf/pZK3GPmVv3NoHTYMkyMJcK0cqqhifbG6aYzFLvSrhu/1j2YG1JRUZfNaLU7JXwHaI1ea3RnOnjabFNXz6DxFxlFC9yq2WnEUVLVlOKCJVALQ651PM99+ixkcgR7ZIQTXUcyPFgT50acfk+xShFSCauZwjFE1o/YRDBWUfEMLiZ72xwEk5BXBztxc0cHmc/6jMbJs8q/nmKeyHC9kvq+ycwfv5zQ/SLn2MAqYmoeyepSX5v5YMSFkaeWSrp104rj6Lyye0dpNBDD39sFS8z7jZu7TjPG/51tkQQi7NRdhENUBnddrjOrVME9xOkEbh6tQnaHDLJXNd27lh48ND/EA4nGJBgVZflJHyinzjIipGLWIb3QNjA2e+sezQHhSqVlJzUDuC8WUMBFrPhXXnkj19CR/5P6q24BUWS5l2QFgWSEFDpJ4LCI+LW/ZdqcKNKhR5kgD431n8eEvMBT5cNXGMhFkQDIRIzZD/EGI01FuzmrksVVmBvxJLLoBkCuFCVFdlFQ+PZ0ytbY6J5XkKAFu5Z60ucWSclyy+Dyt0SncAQ5iM1Sv55vkj28co+CZjvy/9U3pCL5QNkr40yIzPfc44Cfci9tcmo9RwOBmtMaXqs+4ai0lcQAlgoYHGGKaFWntCqTr+rUidH/s0xDQh2HaySdehPut9NHIjOmR6adAGz1swpH38KHO0RNtRUXlKxapOKZqMt1x8Dg9XPTcX9Q3uBJz3FXMPSl8GacusWdra4/9k+aMyBLBGOZbemUubdOg/ACCURWd8s52QbmdcrER9R3vQRDgYoXhMLO5ONVaRmyea3EkYd2MiUZflGTYkr9gn/ZY7qKE2KJS3Qg6V6pZF1MBe4IAQyhUU0SQlKsGiFUnDyWVCAuDa60k8nkuz/bZ/+mkMi3B8i6yuoKLEU4HaTNY+EEkIWrPJzNw4Os4S61mgEX32+wGUHdfBX/26FCSBdXShKII8x8WvvqTm1J2jMh5TpB0xnXO26t1nAEtFSsDSL8QGvPhkiSLd9I1Zt1kdzAo16WqMA431RmoN3J5WG+e9Smk+8xsz+Ev55RDRnQvkfFhxwaiikzO43fRlAMAJngH1CKM0xfvgrkG3DyLyysM4SB3+jkm9Br7fIr7gFk0JgTigYxj5YJBn5u7DIgdPiX64iC9VwxMuAj/6Bnk+AoeaG1pmqnwrNjXNBfMDLT1koub0XysCRwQBmVzitoK09W+s5XV+mbZuVxbxtpRMqf5nikwbepmjV5HtKa6XEHwd1iP3MEK+qyg+WzDvotPOn5e2sALMpjc0nUM6RGQlbG5vhe2bbSTQIRHT5MNIhskklmyGlCd7/+euFg3jtPCIHO3a/TOf6hgB/Z1BNKHdhkxEDpUg29mFKGp1dc0tVmHP15dZYd+QgfCAq1YHI+SEzSsE6w0MULL9ap1w2FO7Hx2qUdx59Xy61xtrp882MbQiHSf2bOQKkG4Ekw5MpyvE3jZXFuzQTkC3eclowOqHw3foeRP2OtBn1NozX4Wqzh58cpcTEl01BUoPEMa3Rco0/6AjVDJZAhRLBKNJs/CZ+suL0qvRQpiqmPSDZRC3GC/61Px9DdRhC28FRqBU5O15mf/kU93H4Gh1ageLDLPqoQiPWlZPhONoyjQlAoUU3ImeLBohGWUh5P690ZcuCqEX9f0Ne2S6iTl4RDeXNQtg7DaW8UKpmr5ZMmUbWtFJRHq4+/iqPLjbqiOxj51auk5RSuwxg6RzFmKq/xBDRNTQ7NHQR2lOoxg3s64V5K45Wx4Ly7pMnbcXhLT3rZoFk8q2/FMYEWC3kghM+t1EODXGvd0HwVjMCJlr4X+sVkz6/Sk3AQ29TuZkv80HdOMJouf183dihTN1gCd9yDG4f0xhnQs5+EfaLSMx4vzmyBqrHyLd98xjZUsg8fo/kasHWqeygixaDQgPq98BhhmW6MHWgZ4ev4yEc0aL/3Yhle75Q9MH96Gt74uecgl76dtx3vtUAGcTArZTRpeaIAtZlryNVJF/gz6l00VAopMpKdafV3tTxpab29R5mp+cYfCzpVDUV8iN/SzlWUFrSgqYgBnelrlpbFgPV0WkPVNa/hxd8eFKpa6+qpPBIngSpyL9T+ZyFzrziEg27RPw+xsaksCVZVMjrhSrl68fQnlZGul1zKoJ2XGhf70PzjbHf2kSG8JK7ixF0iQq98BgKmXQg43aCUTEMAcxvQcoUMnIOtbHRlBmJ9xFW6tQ7b8Pn2GyrUwmqQhjn9AUV+fi1DxEAZ4qOWfVRmtq73I/yptYNP1NbWREvmXMQ4VaxhPf781AjXkHeMQinekafojgk6y8F041Ze6sG7gpRCMv3vmL3v5h+O+ClSoW0l4Zt9Ztkor8CmbF+k2wr/gy3ktENksxpA4WTVX+hcxw5qp+Rby1pO2ipElNed3JxAPd27jefnvZJgQbkRMMoBoaofQL+s8cht9Te0Ijab5lUwr6QY/M+fI5ORNp2DOJ9sa1ZpV4rfz81OrZMttYK3PgY7dvl+zosZRN3UZlh4aSVjdoNLhS6IOj9FJinpEKIHw7VxCi773YLUSQht9U9XOE7KvEyFoIOHOUJKBMl6tdpJvRfqO69YvSRl64pjmHsrzTf+n2egA8lgICAOcnL70cGD2nKtstfa0q5k5rKT5r77NCq3Hh+NZOcXmQqD7D87zQ4oTTwoqBbkeqJ4/qlkdqL/r5a/z/QS+lm6aQSJOmINjfsl6DPR1EETk0DWSZJpL6aj/qWDkpBFdxHJupMRcxEL+pZEWo60qeQ1LCdGJVmtTca4Q5uLrkfzpCIhVnhm+sphyqDNDKL1/M0EYpljtv8Up6N+VMih5dzk5cGl2iolgbR+1RVhowfRTJVmVlBf2GHegBPRXPB7JuAZuODyvYexo/nAv6UqSbvjRLarmn69i4dOaHfuRVhZFH7Om9VrrNP8utVTZst3BHFOrkMz54M8li45Vwde5L6qPw1ACnZOgK2y0kpZNHUfLJEtzt1Rz0vQZ9jayNsAmbe54Ov4OT+4X8fDZCeidQdlZUK1rxsIwrq4BHzp+wNq/2JXxh03pjnhLIvke9Te8jLbDc5EXvWAHSbXPwtJ7jreL8mo8qHdZteI0E29b4K/LieRrfqlIhgAOWOB2/QmBZlbJZJAbMTNKlyaE2QJk6NaX9y6lZjx2aciP5gZk70epJ3nu76RyJ/HhiziZGlCU1AsY1Vs0jwq0hDdm/4o8QNhdR4O1niv8qfeCmNCRpb9x07GUbU6K5NSPHesFCVDPotXVSo+BIeteRM2ZQy1b5ReWhNr8nATEdNvWAtSmNPt1Rw3KzBBMoq1FYUqi8o7mT1HosxuCw16kA3bH8sR+v+rs1G2RBPKpFfNcoPwFx2Mp3cJbnhjy0/D8/dtq3mkOytaHTRj7xd2Ct7W/ldahCpitDL7BrP1Dli6NPUvDw6Quvy+qICiCvCdmqBsmwla09fRLD0e6vUhGB4Kq3N/Pqm/PoXBcpV3ikiYlvzaJEEAOIgCUame1ymfaVs5nZFZZB7ZUDsfMhlHjAB1awOjiejEgrNEw3KJ+ZH46GWWrRDhyQfABngjY5Q5K8ChRTHPDNcFgpDIrmypI+RWgnH3IE/SHE6hhyj5dzX1v8Bum5UcjKvaa+1LIo3atpeZ5zdKhDRZqdLSjCSmt+N4xi+w5AbEeA9HiZ4c0HsaNG+83FuXeA15wst9NDqU+43CfYqBeKS8YR49tUvbjBaFZM7DCf8bIPZltgOrJKOw90nhMOixU/zs0Sna//q7WDQfQGlH+POBaUNGRu43yT++Jb6GhvOKyyBPbIDjWIwLGz22+L3EphH0S576WJlpY+GuVU5QnzpYCOOEkr3oxliAafghQLs3RWpl7Tg64DQ3XwV5wInsy/cBYzT6Ifmsso1ShWxEMxbE/zqwV6XgGcIznDWZbEE69tAHpxv3Z0XEivyuVhv826XZvqvcQUbFMcvgGnC0/e3roxY/3LhieV1g4jdCO9AwesjR/vRwGJn+L2QUQP6jn9dAP2dgt13arCji7Ki1/xpLohA95tlk1N7lm/h1Qa16waJmG7pn0EZYSVnQ2GilAo2B/eqjrlRocC41+tJ9sqGH3VUGyZSt1GLHhohuk12nuNI+8ikxwXYGH7S27c4fav2Af6i8gRc76xAn56XWoKmqdCmLI7xbAyu8tODQIacBbWV4tbeCi7MjMkJAJ78RRS5+gqwwJm78J30A+ggHTHLGYvWvjAA4GX1gyMHd67Qk3nsb0cHZOo2cM1T72MJUmlgJ/KS7Bn8BvHCVV1q6NGhubt0OX0mS7BZ1UzVTzgJny0EBmIJ7eiWAKuWcSuO1KvNQrVl9RUyGVc8cmP6frPDFfrTEu5UHyV8ZXiO8yskqHLH1SBtTX2ttjV6zVZkOhG5x06+bbFirYo6hrGw+A04xBn28dLVjEAJFMxKNZFATEGQfCAPkZ/kuBRRAXW10Oz2sM2VjvMYtarTgz9BrpSlFekkKBqZ6UXMnVj954fNvAPKfFvtelHcdeKWHRtT1LLDL8CZ49qel9zkIXvuUppXeKBBG49V867I8LtTVc4m8MKzh2hFH/YASZDk5VvbliUa/tsNDxS5CsbojqaxW4j6xCKTTOuVX+sP6kxPcjspCOmlWV2Zc1Z7O0d3AMPQmifWjkqRMm1jrIzpwb3zul1nJ4tivlaiphG4oZy5iWN11brwhPVlxF5eLxnMNIrAWkE59SPUPv2YdXuXjG/GoZS47x3J0MvXDE760vnTe+QRhXMoit9fL4WlHMCf6s3FFGtL4xRhiQumkf98IcMCahAVxfR0zkuie7IOXtc4utl4lxQOrntbLlc1SaYtGTmwdhUDuvTK5TEzxYf4vfyhE/WE8VDI/K5PRfotOoFC8Tv+Gy81c0NmaoB7cOwS48sTUTxFSPp5u688Jiu5bZdO+IrUiJ4wZ+lUY6OAlcNI5O4bPbAQvYQJMxoinPI6kT/E6cSlPmcbyKcDh3cUNj1CTH/9qLqQrEHQ5VsPdzd8y6yNN77qhJrhbuzfylMWTnNX/3iLy+W/OFL6icjYT+hoR6TF6+WKLPCYfNdcT+S3gW5tA8RAndFKNlgjAhwHxzR3FQ6AWKBJfSEtmLZYJ1MpjcqwdjOqkYqLGOcySY9itBSLqCao2Zwm5o5ObxhrLBJauz8kP6CAJFUcKf3/cVdkUqevBpMax9mmy8zY+EVsdWCCGWwOmNlDX1pQNIlf5jHe/61aueJEjJ9agGZZAElmnIHMsxFMO/AWMjpjdHVxlP0oky4bjZaIqbnEliN4VU96y0yvkZDWeFl4g0CSUFZC4zkh6snt51KfVptkafz6q/iCjqKLSDTQCTvMGRPYWRipJvNsmOb9spTYJWc0WYrbFVx3P7kBcnxkYdIq2tbQyNBhVNvyrNdB0xMMGiD9LtNK/Mf+DQGuI0w0aQM/5fR8H8SMiNzXN3wVvVvtS1oPKSg3ao1ebFWM2Ztxgp7ObgE8AKtJ89DtnTBZqrG4JQGCdxIkW7UdHl0foz/5FC5nk8WRIZKjEfNVdHklZenzEHl00frXJqsvaEGEREAjfsIQbM0UMcFAKs0uUOxtQu2iGhu80nQfANlXtyGE6OKeYuPJl/u2UWqgcbTFXz5Kto41ivuKRsPjqM83K86Oh5IomyU/gXvQo6Gc4RjMJhSFET2FHvNH4WSyl4Ys2Gmdbk9NwczmGQvaAYoGdrcMbVAZ1kUIWT6mPVGGHL6M8sXEvfOKxrYBtnnVRHhWdIrWGIDxl5+CxX0ejSKkthdEyi+kLO5oSHdOPIAImncsk9u7F/k26SnHGQWBEtsjNZ04Hjlzn+1AFdEktVXkGh8MCjHmMKxA5A5IFeqNruHatssjpkday4+b9TrtQccsweM7QtiWEX5j8VMrq8Mbx0tahZTPg1wphCLHaPqhFPMqSHZojp5JC1fECklh972UD3Yi8ovarsojQDPFzg+b8mvDtlrlEC1tVqWGtmrwwGTWA43vLPmX8QiIAuhbNoj8gvhlIlzEkeE0qvyzt44564pYRzAnDFQupxu9Lt5T9kH+iDAO3EZolRESU7b0t1ESB/Bc/hFJP4Yvx8rJbIVTCfbgbtbPoqPnZFk+SIdivrJG3ttW1vYx5bjKc+TnjcuBbS2UfAkDHtdBQw5r7x2QwOxyDE0UTVxnSx5iv72bK4m5VwU2ngdxIQSMq441pg7KC7FkAsel0aSVCM7RuazvGdQTWRwC6chexdvAxCeB4FLxVLqEweaQ4O61Y9TiKWTAP3p9oezd9SaHeYUE10aYCeYQ6UnShwB1MzIdjKrlommA31Phd4zOXGDaRuCLLxU+om+iFhSiEfer/mOxLCt0qesvRDpTu/p2MX5A+I8gJNgwy40tGfbKhG97Y+wzEXBWsPN0VvQLQ7eOqwTud/3//pvyhIBPzIs/QxTm4gvPQZ+aEjTaT/0Ok8Au8369JEImEvfOy8N39yez8SPNvUjcQHtVcyTxdg/u+A/CT3LXLt+i4wwb6BzeuS0lhq16va666MC1IiRhuz5HIqEm9WU2VBR4zguV5fab/WG4cMst8HvX5JgUag+JEx2+2Tf3QWT1DK6LX5ObmHTVEtVZl/tHcWCkIqFdKusbbBQsNzOYuEHlmqJr7UVVqN0v9IcrGnaIs1saeX7vIuxEJeC8MH4mOzhgkUa+hQJ+q0j/nrtQpoC0ui9AZ41yl5UzW8zpPfk/R6Jpp7LhbgiyXfycDJqeeEMfmtDsNKnjyeKAAmpul4lZ2HqruNIt8uTR7LKGzbl93Zn8rv4HDYV1EUXr8dyCWrKuK32gsWKHI9R8/HvJJBMD9eTyVSMr/wwyCLIpvDW1sCaLyL0Ieub8kLaEfrxuE+VMnDrD5PM3DHKbPIkPBZp64iBrNmiQ0/XQ5iwVQJFTuO12XXKi+YMaJkaJ1+azwF0RDdtWzvy4/zZDz9NnuUMMYHZar6gtDHXwB94/VXgav8rLghpAbhg/v9DEZ28XlhN/dYubsx0vVO38vJZ34xdCf2FyWmn+grclOgIlnfzXqe/JbKL1aNA0raZ4UwuXwC3AkpLTGWaXTk8MzRoNU1a/U29Dtk5SBfljO/TpYSKocYtMTWqm5LiW7hjnSKDQb/YNNfCGoUcvuJzUHl1e6F46jnsIH45Vg/VA7Wx7Pw1TKova+A+9h2/zgqDClaXPrUqzzRI2kzfOmDuNLJ3uMMETuDSwxIgeVw+lMaoQB9hTQglLv6wigTzFVOBRIZZLwP7KNcyKZDmH9IsYZMPWfw/hbBBOxz5bbzRcUe0suydneth5ypqM9Ppel9ew7rpC7Iw4XaXIZrLMBqYdP9s9xcyc9AXC07VY91gkku9HIl2Uu6q9ciyub6DQwR24KZ1ZQ+2pJegY8siM8z6EmoYEv4TyE6Ls33zw8ORPT3IB+dCiY1vRe229Wzu0X3As9FDJFiEiq93oKcU5/Ev1ct2koIJ2XwreleMObls8V3HjcwECz5SfzQF+rmhkU2zsnVBYhxp71NzRDXtLGgXtw8V5qK/Sq/RO36V/+Cpl/5QarNIHZS3rv9xRKuho2kwPQ4mEn9pQ58GupqqUyHRj9rC5pfMNU2hfV9RjBYB/KsaNOQRBuHIFeEpyjCp95FuZckYg0GySO7QqVAaDWsp3Dssn4k4kc0/rbk0XOrz164xGRdz/zEWOQIURLforC8O7q2dmSMkjwho99UsNe+AexBN6RKA3DLgQYpThvgcCLL7YMkXcOATxksSEgoJUguUblfVFKxYxoJKCFAyns+2OSXUfyCh4gYL1AdnYy3KWO00XVuZ3BltLD7ORdw0sHVEuqdoXo0Vff9BjUiHKqVyNzfj6pgZGViuwRP4IUaDlBM7PN8gtzZ/RGpjfmsKH0jtRQSNiHm7hJKsth6seFbUbjD2M8infjXsAj7A9W0TprHoBnvbW2UV9F+z2Ol6IAQxSF6DsL9mL2w3/pIWem+5qSHhK+7fVZNm2NA7mH4UXcGPSjTWWwqeF7JIGE9tXpP+2PozwrBxoaiVGttpM2VzhhO4AHyYxCKxPDUR9Ccox4otMIRa9iMiSmZ5vsvS4OfOUX2NRijcKa1EvrCzfYkfPJB217lE71OKyRCvaJaLDEloj5Ux2Hgr+51Iu0JDeMdLtFNgHKQo/SsSwvBXbKKEleBX/xIH6vEkzQQKhpb1G78W1gQEMtKoWimlLhq4tSe5ZWK+6aTPPsqg/34ioGp9gBL3YmwnT8FLHFisQ+8B2Rv/I+0ECeXSKAGoZ2D6Ivy7U+bqeXLHF1aR1gVfzF0L9Y03Nzl8kovGnYy4lCsHO/NCoJhd1RjGtPIQAVYigOMY6pVSS1+1kGtQIEsDY91aMRAFdQBTaM9dXseIvsIFINIx1vSxAu8tgaVJ2a47UBeqVy5m9VpdaqOYr5fDC4acNJQx7cbsnHT5mHyyFkKCC1YNTrsyfTcS5W8yW6V3h1GuWh+gZTDx642ZgKJPqHoviJXl2/kqFAFaB5zQ9abprkxD5VX6m0Sh41Yfa522ewwiZKOffSHtcQhvKwa1mrAvoJHFh46Zur51LfMDMoIOP2UgfpMOxrnrkFKorj2A0HxbB4MTKidePHaFsLJ+/LgFDhDeglSdQ4Eo5bLPukAHhyK8UZ+cE+ZzZJyQEb+oqVstbXK/i8ji5WXTdzSRVfJIriTANXLWgRhP6d/iTqub5de/YYsG6grAJCDmu/ptHfYrZgzD+EzTU57vQDYLFRZX0GvKPUz73Zk2l081/OQtuZxG2PEmyNOKBTu0QXIuPm1rmM5c924q9iuIBNOqtxn00XgEczXr5iFEf+y5gVzXAOEgBc4PnOc2R+J9ERtNTIYBCIB9CJI7PTPcLEbxW6h2wb4pTCan9qvlin681TyOP9cfdwLhxAad8GfIVk7KA74Txxq4g4fE6HRTfjzBAjQbnpaKSlUKBCfd/Pod1ve0za8bv5yhFuCSbiNLbNuUfq9W8BahgXHHcFneIuOMhWx43n5FMV0Wg25kEeCTYy6sFJvzbJCNziIcL5yymlzirT9gvVTAKIpXN1R/iqqpwPK9rtO/8NKd9JRQbc30dmTgfm7IfNVroWDCw3rE+VmRsAo9BCmlhgaoeQmjhmdkY47OY7YGPpXye7WdJ5NoPvU3/PKiNo8XxSGUGyRosCh7deQkC+LgpRkvONMGYSLlkKG6ZGcWJV7OUKjpS4WkmBHa8E7EAaPUsfugywZvRlHQC4gshm1E2gH7B70lDp2SlsXeW6DLJDx4C/LDukJ+GpuoaSIlxn2VSsg7REkn3XZ8UmiV552gPEMHmrETMLsAhMxaSD/nMoEF/qbUxJlJ9AYwhFyJxd7hihPQolAvFrkExFHbICBTztHrrXskS6GLf24yZw3BdM/iJU2mM6RuWX479jSsmbq+SQkys6uevTOx36FdOnwi0V9GIyViE7C6w8DDilVhG/27nbYiXRk8pWt5Lp4f0FiKjQ2YCGqcaRPi1p294Tc6ebiXom4IkUBcTufLHje5CAkhLWfVBflIjRknpQSo7iF/UTHeYUyZpjWzXdjpbuFTxdfJxllEHE1FLffbUaqgdTo/Axy3jGCujzrjfDPJK75ROa79U9lbF41Wzr0JMBlKJy2JtyVRbnucJYRffXXZSoSpVjJKg79T4rGJYHArJJ2xqN2+B8bBU01cRuulqm7BlFbN81FRgFDLrdJLnr6G0qD1fP+OiHGpqXI8lI5smyBLM5rgFUIg3VB8/i59wiVbj3JoSIXS/oQUZrLg43s8tbtzlI08cVYMdLPEVRU+JsNxi+j3ZnznLrtmWScutvI4IYWX4UnCWBxa3fEJWM6B7png8Tx105b8qgH6VRN5DqCgHXOo9qJJrjpH0ISKE/vNeO6YhJIwi1ZCof22PbbVU8dvzxRyjJ7rnnO8HQCBm2KuSB4W/vPnfSxznfF/lbnfFBPj0ZPwlccRYtQQylIhmsICBsb15EutYRJsbQ7iSihUasp1qG0QAJdaJHw+rhgJhx2bYi470pxh5tqMJW0MY+zlPSDk+D2XueYUrhFIR3kq2p/b4P6rLBhyW8rpIgvkfJx1/EnnXD6Evj4FicbnYTiMkUupNRP8vj5alK5KW9qFBRmI9cV3KGzB9fYW0f6xldcLdBtcvBVBrlM9S9BRfxULJY6tVd55kkLnoaVBl46W2i1tv8SIqk6Vzh4J+yLTGHidi7kBJ04ZQrP+9h7eB2bGL47xtRFB/vL+ZIrmv+S/Jf8LzNld/60abT8SAV2fKs3soEMgo2QwzVKl5SFnzZX0UxbE25aDRLUSzCjcKGh5PIySsX5qJrTPYpfJrYMeB5Wfg7+gilVB+zSaWifw01cYIysdtOYE62Xy/+s0yftbbk2yuMicr3cbddi196jmx0T2B9qDag1NcBOOOeedyg5w4vunLwfZ5+2kbWqxI++cpvv2X7AxZWCw4UdmslHaS58HqvedL9IjsmabP39iwTzbX1AR5ZgIbyLcOgjxnQ4g4hE6mJJ+78X0rDJTDJVTylq4qNHuKxRxQRqajGG8hY9xHdVoZjgHsKgRt2TOdpWgaRbTYNCCyZQNFZp4x/zv3JI5FNq9F5NwEx+yKkI/AfpgSFUQkV5WJhcfAWPE+UisD1bta1E3absVcm9H8Z8jjetcSaRwn+xZNh7HbOYvEFHCFuDm79wQBNwyToTTfFG2A3PcsprKOHsJmAicLFVMtWVPpcNNQiddGUEsfYFSy9Y/f+KojhXgJc9nT8jpOR1dGuVmbrM1nJoHwKARPxi2coQYriVJpUY2FF2B7DUTYTY94FyuWW61YdXVPEeEap0j6G1x5DM0MREMr49VMmWQ3ADzyc0X1htB8mQ/j4v/XVh8XJAzgBKir5xqPBY4ojRl2RQlh1TGWCEILoOOuDf9sZEIOFA4GWH5Ut9S1kKgRfb1ojrnNpXJ0KjVpYXmi6x26sGG9bhoX/sQxwdFvX4OOvRe3haG7o+EoALazTS9iscSSb+6WiFCofSnLCUHtBPKA9pH6TSC8++Ic9oWrLbi99Sdtt4IaI74L/140R9AicSTvhEUKH/q9RwRgqtjYtgzWwDHP01d3KzACcJrIrtDlLzTgUbnfxKpsxt5N7X2Yw2yZ4TNm3aoM0rVahR5HLdGJ69oJo0cYY+geHXD8DQQT2N73bJKrx+8yEMt+hsnEG6jiWPFSWV9SN3vD05WIcYtWH6ltDMJAJkQJ3Eqy7Mmky3hAwKmgjUF+sffzxphPPgRLeAUd+sZBk+alTh2Bg401ab4jYz0JjmCBnGwCpzKRJLp0NMJ8VUJ1cQz4FstCiNegQoAGEVFWO8nbYTjpYmgzFKqqIu2hDkJ6Rh3tFo8+dAuzghAOJgNGUlcDZRuk6zhUcECZhzPP+4ofH4H38BywDoYNDHHw0m5K/PZPFfa2nzfFZU45hXyf6PvEpbnMJr0+YvypiXr5nseCMLa0ClSxQz6Jz+yReLf2KMoZlMnjfGDpBz6du175RHeSiew17OwLJlAvA0dq7ng/dlLyRV/OUOLQxXIhKu2/4eOwjkMd/UkUk3pNvvG/Hh1b4JqE6PEMX+4cRZXOifD1eSnL8wt/PYbgc//2dEMf883KnLLjFEfMMZuR2xll0NJ1Vh1m8cFkLKh6WjT5zE2b44m2pHM+jqa5mKblKhqLcvzhQaixweUpnUyd3DHekthjFRrUZMfp+elJ8sXDWMEy67OZB7x2Y79PrMhir4tpWcrI1FVqgdUaqytq1G4MY89m9lcrf6FeHpEJ5+/M38cIaAKzPswPI3RXjslR9tQCIOOFqyC+bOQP8CkPn/9IY4yUW47oprkeCJuxFeWGMqsS6H0xo5L/C9ICS/vGZrBjc7OXl2fyQM/po3W9Zw5tUE2BNNLZ8s/Phldm5u+Oy+899x9JGH1C/6R923mwXBNrQYT8+SdXgL2UO43Lvc+N3vXqNfDj7bY9iWqQQIc67DiqzWrn5fykIO11IBQ/Gbon54teYAZCjgRvFECDloayYfa8qK/1AC4cg7Qgp3vDrbYHgXUEkpg5zjucDm7i7wKnXshaNtGwmtgeCbUgbC20Hh7hUNS6tC399x49lV62yaTkaykwxgoh4mZc5e66csAGuZZXBc3KYDvbTgcDSl/dQtfsqPN1EH4bkMKdDbONUMcnsIkckqe7tMv07U50XzeJdeiFjyMUklVu/naqJiSuVjQXPgCuTSSp3bhLaYTLDynU9CAvsjDuvvcyY1RyRQYg78LV+cpfJ1v8dJZFI4WH4mtzMtAcmoQBxSJEC/gu2o3E0Ph+smPUTJ+tC5jaaYx9Houdeh9YVm+zfMDvwSXenzvq14Os9p74hnRwCtwW3mYvIA/WaWZCRIjda6EFIEk1ebAzlBczHSNbrHdhPLAccQMbyZa2wryK1uzTViT6Vm24WHp1MN/i4DFvU833AEkyfw49FeiEq90LMRU1B6g9q9Y8CXPuQ9lP/FOBOTKpeTEzdDgverHkShdIZWXsksU5U4lGENVjoLMel/DZJ1R9Cay5t61w3NqqDFRVeT9ht8GlU4KhYmYzXyY/IqAjFvzVQNhddHp2Dy9bwTt9Le2Z410Nh7Rngol+EM8NEqxmTvQRRXDsVVrQwt1S0bVnYJmVQ1UU8SPoGW6S+Pw+mC08wqsjZpIMwiSDZ6ctdVPiAwa4MTjWdfVq/1oDOuUUcdeAIgo0cGPcxmOoktPq8PtnT2ui0vmnNTFKyxoqiWTCkb+Ftt4M3LzdjFUGZ23lFhPa/BqWSfwVW9E2g/6lFLtwfo/ucnKhH71EhIE7kiQVl0+QrcJid+DFoUoUoG+EoQZQZOrUrNlYpVv26luY3+wxdbp7LhvwfL89yhKpXtx6d9pZPpI4iWfsYgoQPaypY49u7Ys41AEQ3ZX+i9f9I7KCiV1PZKAeRNr8o3J0DWgNH0ZCF85gUbOYl5or5+Qg8YIUhoRs+6aH2Wzv5wOAFnVWOcF7A4yzO9KpPQ/DeUKqWDf7JVboFv89HmNrJoxXp3Ffl6nM6fLCQhDh2Rm3yESPaYQTagrJtjuHljvKvUxqHnY/+rIBRWaBzq/OTA87g/rkuIawcX8WFtvz9hYvnHOEx87Ik6DZuLqcNLMqk0Mfi87iJYhf/+1EDF5OXKfWfAOs2VP1nrNZMNka9ZxpU7XqwNIYi5yIbc3w4+gQrmPJ+hv0odzUkm5Dd4U47GKYcpcPb5eUGU0dnwnHtv0mWPxY9NDXP3dYfszepNXF44L7EyIihVzznqKOL6D6uN4nV6TgQJvbZlau4BPqWQC3YBuGHzBscNmbbaBZYtH0LxiqomtdRQHJTlZA81C6ltpk5Lopk5ttgCwjB6bm/WSyj/dF2WxaPFJ8a6Dnmfdh4V+oLq+rfVpsqj5A724KaievtnuwbKTorE3WAw9KyqLXxZBrH2Gvhpz5St1QUhch18XSJuDNwj0A92Qp2CT8XDxnBI4G+Etz21f470W00rRqC7NqD9eteLKwrpmhwBwXHpqqi29AmPFshZCEbOvbxo0UVQmaKkVzKMEWJDV2xJHH+wsJOAPba1GBDqPGZmvCXt2BUP5hNml76LS0eI52dV8JWyqHUwo8oRwtNynFE7C3gV1dRUcul1Th9sUihGvzfVOhz+9I2DXdVQGKHcD4mpU62tHu4akrE+Q/V90o+Rp6vjUhcK/QqSnWGZpPCEP99aeBqqy65EP8cFrNaFcq9mp1mEuERoGwA9xajxG96BebetpBojpL/ywXK6IbU95QlVjVff6xO+DSb6C17Wdmw4Q5lwup+ps58kUfaSLlK/GwHDjUlqBFsqiEflYWOGbBLNpzOJNqL0DjuqzH4W3u0Wk8K+Nj+SvrkQsujXTeID5rfvh7oPixINK5Qgvcb5fN3zwh+rN1FC2STk3aqdz1wokTXwi5m53iGN1K2g3568ayD7008seE1s8oOLsyPpbOH4bmHYsQVcbIOf8K5SGTSbQldt/4yh/+uJ5z3zHrnG9ihvT61M3yY1VYZnlt4DBfx/NvvH+LuBqG+phHn3zFCoMPJKoy94BmzyMcAbtqKx1JFkSq0/SHPnUH21HkTy250/tsEWeTts0EFnMIujRF0rf+V1S9rXkVpIaGDuz6DN1q0M7m8Hc+/hevC2KOpH3pN7FvUR6flTJtNi0vZoiRtbJq3k2EYX8s/z5ntVmehAkfejLTIAz9MKpR/qmccaphco8onQx3ctgUs6T6jO4HL7jM4Bej112xm0I9I9WpzwS647TjyIrDAeeM3N/ssa87X26ictaknqBP1ZvMjjlCtkoCbPDcWpwteWpGhhyOxkFWFykujwAUlJD4VCZXvIcuJ78i7UK2PSYA/LcG3ZhzLLjAJY5lu2/AQZLNZWMbJKoG+FsUirtGlBf4XYE9Uy0BBvHnxGK8e8w9SaNzAE3RDh4UayaHZBqy7Vpj7+2cUc+kZkGQJFWgL/NZCmJ/VKNjWwyuqvwnmLmvVZr7zqUzlkIqoGzU762fui461VCzyrSjN2P9HdmmMNsyH1LbVxWylxINQspEYiRlIyd7ja0A946UWgFqc1jgRPLPQQjMO9oPDQ2zFJCVejzf7+VaGAKAigGbNKVhbkmcP0m+9ckGLjSSfuygzRI40cvMh1YSJ2O5A/AkWTVp49HmlJppjhXrdPWAhG/AeQVUqXkhWBRgRJSFXaq015ZKVrcEpsc3+5tYQYJtXv//fhwne5l3sVWEWRpnSN/kY1O8bDB/xxpCohqHJokzEOr+6pUx1cCoVbvsTw6wq9UILuMucSd5xDbdZhAdk1OMugbyT3/FrC0ETsJ8gbJAuP3FMsk6JsGvwybrAe9xYgXkOn8zAqdwrh89a3C4TGFRIicp/aztjc9fyhqfZQ3M6zs9Fq9RE7PWw6i5mdd6ULsTzvubURsFKYS8q7Yn94eRtNwuGyKUKYbS+jCPFHfJ5MRTY6LKY4/MskshOwSgmToAH0sWlO3ih9eKc9uSbXHnVbmdjeBrOo7BRAMzyp+djeBVF26lPu3hVN2n4CrxwR9c5IzeR0iQngWNVHOZJTW22mADlwJODEKgZ/sEfhM0GWUBs/C+Pp6WgmETzZkiaBBCnrigS7ly0sIf98I3sPM94b2XGHHzCVgpM2b4WSSktreNcHHESqr05ovtZAeHGjsnUwDmtg7dEbaj25TjRddU4ByWddgKcVvTyiq2oGsabbho7jXTP5kfhxNupecrpcM8i1b9pACcSehvL4A8LGtoontu+o++m1Bas+zmKvhBd/nDdR1LgyiISFaWQbNP0/vp00C34AEkpUDuZxJ7QTJf6dKwJELb25ccbBrDOfi5SYGybdeRbg52Tp4rG16wqlWeQBveisWECm9gOb8qBWd9AYOgQxoQxH76iJPklcnqbxh00dU7dX6TQylKr7P62pDRgBpPW8YQurd2Ma0QvQefpwAg68gvUj1OVn3FcoHthnqD4AiiL8rphcKNSbu3I732iIyY+JmJffeKiQphm5Z7jc7xN/Ce9+wrJC+ZHCu8IWx/6wHPPIGGeHo6bo2yEJ3i6kc3WlY5NqCfMBwVVnvgIBi2dnpF6tfYH5VVs6EuoXcw1f30JONl2hbmy2J85mC+pGpq08BlskMi3+f+rO3S0hEx3fG11OojjvLKs7MoH9TEdep7LW6a/dteLxWubhV/JMFXB8JPtS/m+FuI2Pq8rp//6Q1CEBQB55sTuBm5g8xdqX3553Riw+RhEX0ZySO3iJ+t/EuaOPwEloeDedXkrtAcBKPwlFxbIp51eslLhoP2lXKCzXkbYHDms6QyytQlRbBcq99spdMwTojWW6k632ocgrXjxESSVGU9vLc2ghNP99u8vRx3P3deiR313DDz73LsffyFHKjASH14l0X1EdkEnzcKDxJT4W+dmyXgoNUKLaL/cpVKgYHbrfB2wW9+KvPfdRxpg9Cq7Ju4wtBwsMyGtxkiCTEEeKoaVNn8+023WMxnoVxHx/4e21J50tnoL7RiH41hrrHqXZAmUhxOHtB9FKWVcJcYBWDfqpxlVkjf35cLSyqSJ/NWnBLGQGBe+4rkLd0mzHwhLV/vrl0OII0C2leG+XGgxy8PjFpDR/v0/4K2fJ1u/2sNiOwpSzLN/B0TkQe+9E6RmLohpXt4fH3tVlv88nkOxXrrhQ1VS7p8uWxWoBqxQoKlsJ4FOLScLLtc81vIKaZ1nQFDjW6Ki9OPXPVxuztpRI5D8zDGPYXopTuee/slNU0pGvnR4BfxWiNMfpAoTuM5vE6ud6RFp50bxM/e+kfWXgf7Z4eDE0BpmgUkPNJSskwKcp4oFLKq/AlTq2SUUIAnmCOnoHIW8QOqaXe/XcHHP7CZ1w6fPZ3WANEYLylbLA2huex4FdXoOnJoavOQWNuSYaEd6uI4fV99Df9NeeNi8NlWhIzQMDBg9VBmEJR5/doQCNLv+pPjLIkwFg47tHOqDNvH/bB3dR8KEMk57/CUtdQ6YHoXsSiyXN4yC8nihFb+u4jJbjlRbASww+0bGZerNoAGcnWQh1JvMKOx9Tn2dOCc7ukS/IBW1ugzjE827t/Bkk3DEWfapopUQDUfUfa57aDDSwV5rqnu0Bdqt/JvUtfKr1hRKlcp3kRxTuZXgepdVzBu4IXEcAJw/HH7QpAn6CwL49CFaRgtGR2/5cBTn6+irT3STIMlJs0OhMMisuaB6SWKpFeF8nLtKdx5LEN7OpzhZZzwbyCeQ1mIwbwO5B0bF+wX6wN+3hsQvF9rL87t+WZa4XWY21mmr0OrZf1iepsknrpLckgkbkyAq1e/aqAJNN6D01s+px3LvPWb/ekrdaO3H3je9JXRN3ALx7qSEIYW2CyMxlMHeje8mN1kPCD9WA2wZC5XbN9YH/QZvsxIt2iFG3ZO+4DpgCCgRsKljxRLGg2Az+aGZUJf90h6mu9XwI4WGHOqr5e7ueIJJkuKggf7k9mJUND9o3vPdnX3eO3gD5+9m38JaX81bsNOYptRVnXXYceaA3yI9FXoITWK/curZ/IDTBWy4l8P7EQiCC8KnSng2f1EdSgJba3zo6jp4LFk73DeuQYX+4a8aowGmD9YziyUqb79HJT+cupBpn9Rh83iL2U5GHpr5iHMCJpdqJpipWj9z0WjMfps7muv6slnOf3665jqWzOEsLISt2m+H+ze050XpvmMuoGrZOI8lyveC4i+Afs8EeCu4XqvJPyrGklDenFMaPSlTKpGVC8+hlx+QjtMzEBe2DMbUyQEdkAjVIqPWrikGTD8O2owVwPL8+KvPr/UliI76mdiwGnztP2Qi1VEQcROOaLYHWewLIFHozarRuBGKltStpmyKnUEUzDBjQqs/CcLzsXOXxL/5D6SGeIOyc6TPxbDvW9lOQAzaCX5xZwgg46YofUhweFtchuoXWaDtfBLO4dwXYxolnutOZ6JpOw9dpsMcFKfZZko6l1PL9ps4Ow4yQIrQnrkNnntlbEh2N0VMySoH10OlstdrJE4khiopyfj6FQJYhRoKIbTUvkUfRWSFZG79YbXf2/EG9Ty4KO9HR82+z221tRaUftgQH+pHt1Uz23X4w4wiKQm1GbEh9wu5JGxlKDJ+3gnQ6M6IempPps42NY7WUNUvJGv6recmW5lfy2R/K/P7oenPzY5PmpUqTbc8zt43hC03f1yi0xxM3LfOz1l0a4RynbJk/qWCfiC3h1c48KwuuPorjMrmKF0SPLeDyqmhTJAI6pKK/5wZWbDd1vPd8swRG0VQO4Hl++8aw7Mj1l5+kvDVyNi3+JJswDz1nTTFWOcuyw/zkNT0FXLKjn6XmOGlU7otM86DUU3bTjlQ2Ce4lVmtNshFdIPeKINf4S/WC7hYxTXSUW42lmkWNLKKGaQXLETdOSt9vBqTWJWr1d0l/+gEzse/dOXb5GXIr8gD5x/YnpFtr1mmsXecDI+b/8DQJpJtCPzxiTnBHPqTOwYerQLII9cnGz0BGywtC5yx9uc5eSb3d50EhcB3MH5rPE1THclKpD+V1sL6+PilvH2utEdjkVMQp0Xc/8HFXgKfBCPidjWZ3OwT85LDCTKQZABO2f3uS2UyuPYgIa0TAmHSt9nMBQ8BlSXSa7GMY3T25ExZtLbdUmNBrsEctcg/hQSdv93LEbr1O+osyFMzwckU9iHZI+ws+KFO+fEj9eT+U+okuqmLbHJWQrmY+uTrlWon1hu2G65HHDQF9kSAj/MQzYgwCtpKp0+t+f0sAXyayBemn9acUgkoLxnuCXq+LriJr/y+3sQLDT5RSF+cbSoJRfp6wEs2Tfd5o65a9/N9O3Bc3zPhu2LtOgWpvnX1UpfZhSKhkbqGT4jYNoN9WH58DvFWwNngGMVFX1xf9L4lPad+iCX5vyEspAJnsIoAUOUU+KqhQ1cRhgOA5k85KU7La+STC0xAdyoGnqb2IWB/ELMhV8XQKAUUB5nsPytBIirqz0GAzJ54dmr4XL/TJbfYT3XhiEKpSAZbYRjaHkhHssLpnUuHcXkEeOV99x7jBHsuX7uOSBY/XQSXAOk5vfPq3zaII0F6n1P+0I/6welhpyiUxV7wzVrX6GwwFFWvxtmuSLVSyaQnfXsIO83O5UTiHnk8MO9XhJ/1sepyGXyUjOoiBU1O2MMsG04JEkqfUT1PAaCUiG1LVoTAqJuQAR0ZpGiZq52NaKV4uH8+YzkmIPRvQuvwafdj42TNrX7yNIqd48LAgSzE90Ji0b/A6iyQ6WiZmyDPQo/PrIvM4FjLnp4B9WQEaHe3+dU/yn7HOjjgJGN82VBNasPfs57T3nKQZP3e+o9sS0fnF4LDs7EKlwQZ3BWjicWZnTAkPBtB0CZyuQNF48JNL833bhRyhtytCv4k6+TKytAjUm1jvn3e12DDJrLDsw9epo9GhvVu5mku9JLo6/5lxRdnVWST9yADgvHns5t1KMtrt1DAkLpTAl/HWM6xgsbL11KkgQ6n7bS9JfMSXonJp/pEKPbkk1NPbYLzommG+X5ds4yKvO0q8KYf7xknITJmLWTmhHuCVWzRAN0hdq+Q2bO8sK8+ehJA4nCx49a6LfvqIOarzAvRDstGdxtuDg2yCyQlUfCRCKFqjaRKvWe6rXTguNa5pFOXglhFD/UUo9VkL3Xx7RtIQDE/oDznhHd91k1x0LVZTxKnZQz393bQsbGev7AlOP7BUaDZsh2STc0UTfF+f3Pa0Iu3sZB5GVUxMltxaHMFlsi/IVeN7hJUvaI4Bamd6JFl58GVJKfHXSYZkZpg+QNRz4paGRYR/JgSnR9Q7hDXr0OC27lRDkQgdAQOjt0Nx9h5rorl4GR3iRHtCoaK42VVo21dO1DY7B4vzJhe6vtMV6a8yDNa23zaneegSboqRb386CYNYygFf7FOWgaFpXg5o+8rkoStqxtkx6lFD0zrP6eGMqEEDnQNLIWBBqatkohaQwC4+z8Nrx0cgK+fmNo0Hu05kY8zhMkt/xUoHekYSIRpHVXe1CqRMhzsqFuheCq/UEn7JnNIgj/5/St4D16l8gu6CzIaSHmeE30X1tJXMqbuvFnDszc4H7vvOEPl7GY9TPkd78CTYEJ8nr/K6VwTDsE/8LO3MM6zG9B1V89m2BXJocfGpk5c+7wiw7eUFxARkGk+JLfVSuLRhe1+hL6sS+U6TNpq48fvXlTnGcfIgduZRPwE2/DIwJBmlOVhjTHSRpQc1CvHzeDQNunxkkYUZ98i4SwhZUVNmB/Lxm+YcDpGCerwhDQAa+usOiYxPPYYSe7r5SbLtjOxELfpN1/76R/N26PqxFWbKG6FHpBESFEPEMzhvkIzA6QccJLoG3qh4wmaBIp+qf/NZ7qOHGN4jr1McOeEz90mUn4Citg3ppekFPBShKieiVWZYOUa9lLp3uYhswXlcxtY94Egq4TB1Mgwbbn8vuAD/56FeOqm7Y41W9mfmLeiKaf92j25/yuDry3FyUjeXdLEktVJTyccRhIBdwgfxH13iPUpQAdjOoYobN1lSY5RZoRC2lIMrj2dknJuUBYV4ey0ElJewYdxiVJZjARydMftucpCXlnzA/LaFR74p+tVsTFv0JXEgvOwdsGSLkuFsutiMKt3kPU+hR/3PmykPm35MExHH3U5C4/5fpnprE2EumzVDvVHZ8P7SUoQeIaSwwDuFyYZGG7lA6aVSl6neVVS2/TvsugyfaNoU2VDDmGiTue1eZvxTg+iQnmTE6rpBNwRTiuMLvL1KnyvaRfNcvN+AuJNkJGQisuo7eOBpWWU6/Q7rCFw4EbjMe6OdWqql3PKM6w06KPHvX/RE6XtCqUZNwNoLEVB91uZJaotJc0jnro92tBle+6fIdJvuMBlXzFXP2AcTgNKgxUzk5mNPmd3rXMPeklEZEr/aD5usFbjeTnoSPGF05SZzwHAnrb6B9gwa5aCQeabKDYiokP/zX1gsHHb3vDBA+GlXui3BP8H3UkOIun7s3kCkXATFENGbq90zjg5I/77Fs/ZN2ILI/5c2yYUU/StO639R5R3R2P9nuNwBrn9h8u15Jud8Q6RRgHNRXK8buTBvO1pLyVN8YDZhWlrsDPfWnHBcGTBxxy0cvRZiPGyxs1V8HLm4KMwrv0pqaxqlkekXl+uwGvFgOe1Q8+EIomjtGeGC2Wiu2aoNYWWzP3j9tAfnk0LfXGhuspAkuOUSfIQz1T2YYf3+pToTiCHBBkp3g+IJ4ZjQYgnJ7yxNw0nAWT+yrqVs1LHJujTT6n+zvAkFEa5hdstrM+9IcEsZ3EwTZU0R99mxzGC+o9aMGoYPLHfZ7t0tII71eSsOvmg5Xm8Ipm1SihN32KoNfepHFJY7zwgOfftxQGUfeoSv93oQtlq75DQlj5VxbYEPoi/x1hwvhOIkZQCySROIAIEPSJaklaD1hIeLqYvXfGA33hofiUI18dfRGlNehIjDVgSnuenGqz40N8abUZ/CH1YdG46YM9+Q3R1lnM6RXdMRB1x8C8riBh09JegXHgri6aG5c2kszL1QqMCJS5PrIDH7aKFa03/yad3NB8icxSHnht1YW4esnX88OqD8yBNakGCVbny/WILOpyFj9Qgi3HXKf9t1T7FQ8w3dF8/rBddawWtq8jyJvpJNDm5NCJsDAMP9yiynnxIkf4kiJUgV6ctViHc73DDDWVuF+2U8JnWPrTlIDreFt4GDaSERRQEhwejJBgzeLzfTA2CblXrKc2o8zbmOcwZG844T/7FuxLvyXsm7X4t8dBblufop8pclLsijz67/LDgJrpFWCzElqjx+DEv5bOma5/Np3E6mw2p+5Ppi1ugtwLcgzZ/XokxVTWnwudCAHizMI1aChGvVnZDsXWJUdeAn1+YeiWefnuGSwe8dOyBMfhYw/5QX7r4aXPxNi87ZtcW7i0hRwrQKjzUD++FpXCxxzGKdmDdBAtmfICQ55c15Xi2sv94MN4AS6EemHxrbjdzhqYVz1X7Qc1QpzI+CdCzm4Xq64aOdkY0nhRIdjr8Pa75kDDg5pttewPvlnkb0UIZNPNWxIBtKIFv4VpMNzETaH25wWFV6fFAC6lM+AXpgf3YgXQQs8vITR1JfVHhYSxhgaO0XiAoXvhgaQUUN0klBDIkUGSkU9T3ZIYUEl4ALxMp9xh79jXyCc+L3s8aWVK8PRhy+p45Qce3/9drFTZH9qEFVMtfE8W4G+OCJ0UfuXDatAY7zTlBp+B4VUr+lNijNeackxE51dZg4XQgOkC17HhLkLAAlIo+R+rfFx8zv5EcaA9ft7oElxgv2ZViz6Hys+MnquNCqHg3idfA48m7LMkumJVX3QdjuR6l/FBofse4isCdxP6bnzP6ZG2oyk5XJNtCbWuljEdBPy8p5U+LhjydnZLPoRIwi30m3EnzDuCUPJjM9FG8EyvxaUkZ1oHM4lAqkQA6wqLe5T+5FiOYnMaqxJ7/+g5Kl5p+QJmuXm1IsVA1nkn7a8AZg/TNvKTAFgr9REm22NY1oBW2fx+b/sUdYaSGSiMM5VQ/JcPOJShpr/N7mGXqd78OThjNQ+Kzz0rlDy8vTsuuc8lEzqzFiR0WNoOYy2xs6dlFx0xEeZOnEPwrGZTBcT/1WlY7a7r+cNRIjVBqWFM/DOBHVVTmzBa4YfvMVriAgWnQvS/t21x58pAi3mJgoP1JArLulWVTvSuhL6BRWj4u7THBmVutXzZTNv6rpJC6ztiRfvPRGJCEetkXpdD/qEAAyViifoabixe9nzEsYjlbGfgB200rDHfGnCFShUMIFS2OoxFL3oZttZc+qMKpqUlKvqieE9X8PEf9NYwOAK5xAQoF+coQLwRJA0eKPl6C6SpllU7TP+3ay4fHm2OPW9LdrVMQx4Xa1Tzi1amxL+ApFZ1aeOWPKe9TazwuWLeuTW3rnplIrQPyXkUzJk69GJ9V+XbsAzOkNfeyQVGzLwgUwzQAr8BgVNxz83tBAgLUB3gaQeWjv8/QEzP1vrRd1SPG3dp2ArgUqUkkbdLcR90N+GQ4nqN92GQoE+vLOpi4UTVoHngD4JHBUq5vA/ciPs44BgDVWpesabHKRJgpAqmYTOt/KzZ5aLFQdxcuPxSjCLdTo3uKRBNrF7iwyCG4AkToQ7kCKqj2ujgxVonkzMhhKjFmQqPn8kzZPP5eV7aawmqr/00rlNzmEyJNE8D184TzIO/yqAVpiPPRFymqw6j4cux73nJAE2xYgGH7a4VEGh62AMkiPEBovyK7rFK+By/C0WhAkdncw5GCAdPwLXvdHxLKRg6Ba4vB5BbouQxRcRhrWoIXcCdLtFg4ZmF1aOq0X1thmW3Olk2C9NWggdRAzRwAxBwrOuXstkkpnTqCKvbl+foYGMetUClAo4R3VDWFr9BwU8nCXWMvA6XTojz/L8E4cQ2YX3ryQ7VTBfx2X5zDRv2OkifsD+36DhYnjXNoiDh+gI9eQkVCACMpvPGk2NaQg3wfo63EK+vzB+q9lx7ncBUV/aDG55u6OqHk22etYGX4PHXQD4+mK8YwMHuO/N5O+3epBlk+dA/ADz4uQBIJNQSn1XqMJZ2qWtENb0jCcxI1HUCSIDRsa4G3erh/zQVGheNxypi24aiq/TjaHfrpnuz0kPwSeuhuYD0hGe2TxUJ92UCvISiu9qt/zYcTCpQX8xD3iuHXHpewFWetBrJKyfol2Fz+7u4rYG1fIKytKPEmeA2DYWL8ZuR/06JT7CIMjBZTk81khJbFZPTwqCsO98m5eoVftiWpnuFnN8Z0JJaTPaL2q5pQAR0AzP6VNU+Z2XFE2a2RmrCdBWI9uaPT6rsm3FCMndLEofg2YZB6Z5/3DZSD2lEINagWdvPfI+JOfLT0IcPBuLIesGHMUAf6ZaWrV7WK4ghkq5fC+H6WlhGU5ST9hV4EK08Sh4q50eqDucTZOH15FSiiUcsjMf6e3yydiAzHK6QoSEE5waQNh7W1JnW/YbR9M+nhVaUqGgO86d1rjg1rdi9jyfegPH/y4gImhb3AE2g+OXfB57GYSDIg/vCgvecb/tT/oPBvTWWWoIUdQp2FXRIU2KoDupCOVt+uLlfwPqN03V9WgiFxQFdlmpWvjvuxKCwyUIlM6Eeju9wH4ep3SBvFb1O75fFBQlhDK8br71EGxgADsrOUgGHQ9BebMteocLabQxbzlaneiMCwrghOvjQu3IRRTkqGExo6dOAeX86HiGpHeL5APLYq4zNnjuIGquphuAMlnlPF+L1CztmWmnlBqHqY2PDvKj1ftUgXA1HyKKkPaMjofA3hZFxgOboiPhCiAcT2jT6qS0PdEympa45yDKPjkaNs1J9LASgoaerLEWoBR+iTTZgc+lfNYOkvsn0GeyZLWbndrs+uK59MHWuYik5Ce9fPOBzEZl6VDGw+u6iwrogmlpmYwMeoyGRMl4pM4xkie+VYRitQEthYobP/vArzFqgD6hfT9aj7Dk5NS/Z0jiD8ZwOfceCWsZpKuWpdctAP2fpVPcvzXBj0TXxT91YGeYKInEroSl5F8PHS8uJv7tA//+ybJXNSkymM16cjLwrOySpK7PwmMHHCfaOLEzfzpXlatr3hbRWANrhXshJnY3gM/LyUv/ysj8AziVefZZFGWSTcZUCambAX567LRNN/tZQz2ZNLAHL3YIWO/3aeFFvVPu2+oBgshM3ODuvB2XsjucAU7JykyvDlzqbsaEUSkcNBAd+jtDtuJxajn1dco4khzgXCUowOVxVXiVyxC941uTANVlXs1clp4XxuFqwk3tMqyHrFXWf6KlHsVUjPgvXDr4RFD9YxEAmySzdBZ8tJaR4s4ciWEjvnpntmCzowdBmCmCWltykl6W6lC3OMoh3X9B7K89ifY0GQT//QAili/BEwGYFAqh4ft7aVOPOx+QOu0cHppmIedk2VYpTJkO9+yfV+70om2wqFbPibktxIka4+1vsix9tQGhOrERNx6pj/vxa2rOClmmJOM/SDDCCbMWymivIdeF4qjCNSb+y4v28mkvaShSCjjKEpBCJ5WnPBsaYTz4HZ8cAdSLwrfuo7w0Ayk/ylk81OR+FgEXqQVuom2Rc9dqvCHJqew8LkQHfGKgFr750wR5wJnnBLy3iwfJMc54g+ykCalCjGGL3X+r+zRm+vOMnNebIXBXlFsHBdJUdkg8bWo1PT9LQ5ry4ilmFzYcHYI7zn0OPgyW16mOIUYJy18rd6HayMkNtH3lCFileq5NEVbB1cB6cjrjnS1EOPF3g1bdJcifYz5kq68EvLit4wuCbv6XFNbGF0c94d+DWkE+AkePznoJbR4+oaE+B76VQmha5FqnneIWCcXD2U0hbsnsov6VvREkPLpMdJ3g4nWptRJDs6ZIRhzqMEuxOMAAc4v8kO9m2BRP2aV27y1xxnTctrGViJvyV2N5f3mHk76YeZ2KIGcfvFZ7sUzGwlkAPxbd4L6GvNMwiGuf6FPImcdjlai7OyumHv27gCziuDLW1dV7FAmbUI1ocJVgA/A/G5LsbRBVnLyPaj3qY92nDVtZxMpW5m/wt/E9SVCcvCUD+IKrmgNlZUq9c+ej45SIPTErUlvkDyv79SVYN5GmCMr7SQnjal8swTR3OuC6NYCXDJmJ3xCIx+bLhZGmU15LPy/W0JZY86hDGhVp0D/LGGi5e9BhX6R8C4XFMq5NPqYIWdG6p5ks8ItExH38aJL4nFhkkCxsm6itvS2Idbf22oeMrhl+CEwpx6Kn2Ui7IkL6KZDTgq8PKI1EEIQuGRu1foznW7Yew6vym9ll05nweOrLHcsaYUue4MLAXAtRduJuewaVrq5+NnFPCVa4zwwgqmLpT53tYJ9NpPC+g6u/H99pSEJQ0XWbbD9GSR06UwMUn91KlWXoOvsX7e3oAr1igPloiqg3ZJjn+WYlkSeuysu1NL5xYwl8g7fJO7xXueTY03+jg9h9qfQVJKmIKV7MQ/B8EoYPI6CFPlyzpQlLAyeHP4Q8XvPKY8XITZPm1GdcpBUzzTNFMSTayZB7gN/D6zcrZMxdp3K53pspOUEwjcu3VLSb/uuhfr6tfZIOqAqrNzg2cC/ynT3BMTf7aD0Z7Th/t15V2nNZwW8H9Z4Q2grhy4HtKu8OcZuQ+G69mHjtfIC2SoaGnu5/0QQ7F2el6x1Rx4J3I7b5ddJOkdLVSN9O0xp2R7RswRqRB9Aiu+F6auWN1ebsA/glKJL2GxQVRyl6etbdBgUIRdkC37MIrPrQaWXSRyfOe4+fuloRW90dJ9Tzte62zcgSAls9ja1DW0jiEllji8qZ2h1QfZm84ENd++f+VMVMx9+quOOheuH20Qrt6TWbAOAYXuBv6jyfChozkhv/2zdgMnThYw5+bPaFpm4az0Am7UPCus1exWniPSd7cSXfOKsmHTo3WFjP05J1kYPeSQgDpb6oc1Wgi1KISZA0BVLW3Tkhc+rmVc/LG0QXdnRN/3lqO+WlHCl/3t7XgJk76yLj7Gpk6v85cMBpqVJCTBOy7zJkx67oM6tPrPY/Mk083rML9ZgFpenVqfeLYTeE/kSd41y+ndLFdRtSVxBjDegLSW1LSrOHLDQSujiOCTwKoYAyqurkiy5TEAOGCHo0n5e7qMGpPfn1n/8ejDQy2hSGGafj+IxCHPLBS9BzSVq/e3LDV6yLbMb/B+u6RZh3kDE60vjlIADa3DreNvJ6SNbYcu6WbGcI5F05RkN3LfiSKMMHbT+349njC8yPwlj+q/rfvBVrilBH4cQ/MZwB8hyJ+qJpRqmyZt0lUjrrqQgo4EYNe1yfmGwIYpzr9OkLVZetznIRXDwMEeflO8MEiVWW4XwIgKzAq+IaqQmjFEy20xRcRJgBpvnyxlqk2Kj/L1s5u9iTz41QgC+trRcA/lZxs6vFGRyIKWbD6zGipNjhh8ps+e3l5xnQW7XYNBMjk/pzhSqLCakQIgxd5B+6icLiLxAbQ6LNKpsqMNxyqyZU9Fi5jvTYsDIBsribR2UK2YTzrj+eNx9bABSIG5MKGJ6bRK0dnR5JGv4Ueh9adHxRJBMJkQGp0eUgZ+23bpDiN1ChmyRQzrHcT6FHYqzcW5EYALPjVWpVWFqvQPG5MCUdlcK361sxyi8BZUzEqsSk3pL0UQPNPkwjjRjfQPt3eMtTpuDUkdMEUHl+SPeBd22dtHKcPixfjNRlePUAArX+zfJwydUsM+dPPsMeZWIXmQOAqhmmNkTFaRbroOeiIzTTeJNsD/UVzpYqCPrHe5cYAQSVqkA1PPPtinJcyy0G0WNTwx+euFu8IdPqyDnKK/9SZSDh3w3yHRsdjoVOI1zNBtuIBvxcEGUa7FUXqLE9+0P7ovKoticjTwbN5oVA+sWGIicATU3GPQ2+ID+p7rTNKGP2JOVqaDAWW/T8gkE5pyW+mrYNnf4a3nd+gnOBy2P651u7jdaDpnhZpgPA7WS/rVsVJp5Q8k03soLfncEnzo3so1+URP626TE0tslNYWUuJBBv1luD2pL0MAoaMu/hqmJjCZXjNgh5Iwt044qYU3qiyr/INmLqbkwgqIzbB3tkY+0QXXg4GG5mPpGsodSoeF/CHv9TPlzvlL73N4hZdcQ3RtlFVv9eoVLZx+WNXOen/8aZj28M+6RQQjgDvoy5I/nXhys0cNkbtfRyFCMjXjIRuACaVsh6nDOiP+DFkt23iEea/rzS9tccNeTL7GCI0GSxJidFhO8IC4BaS0mGA8JJhJ2xQqMdMLoYrROS51JqdsNfev6kARYc6jL5Qd/a4xgKg5vhwqDly96nlv5iOiNEQNX0Ywajza2W34MN7ylgxBA+dRZDxbcdCP0ZyKx7hU5d7rPXnP9cPgU02eelCLr64sPYBjAl3HTOnQoh29E4m6XHfSfuv+21v7MxL67frR6g4pJge/BlKJq3z3+Er1a6+S9WvsxS0eknpPN19YvtYi9Ivkmu0Y9HOMZI708wJYlD+lz6Vd++GAvR8r4m96+ZDmiPIKLoGKI/losd0GO+B1Tp+Xe9QKjVpswh9WR7ZpHMHsB+5nmKXq5D6RQq0fWjd7a8AS6UmARXpU/3zPhW8jaEfSLgQZ9+Jmzk5NJ0G6ERI/U05qDcG+Jjg2/p1Y+00/L9UkXLa+4Fs4wTXUaayor8nIe8g9IaKwSfFoL2LPFvKIWsIKyBfStHKZ3/vNinj5NLhAcS65c9VY0hvjC7tJip2rknnirvKcDTAcZxnwCBzHdj908fHkiyuaG/6NzkdcJH3Zmtfx7jjVEYws6Llsf09aPxxVh05DMQ8PsBaMlNZBVVYOPhZsI3ZUOz0AaFXkyYPUzAprBuxpaNGGQbjoKkfWoqOJlpdWnMw+o4TTGcuzapLsM2qDnqMTBIOHmS/d1HWc4QLWbX/fC6nuovgmrQWuBN0V/Q74nz9j4hWqHgTR2pnY+oxXQwm1tTscaIAwc2+cSecaFm5gOUc5lINYpam+lVSuMHbwMGM5B7HrUMflS5rjLh/pFhvQvouiuN8gBBxjxwEQNLMUkel+FZiPCgXgzM4/txvTQ/tBmHse01ZJ5PYo6oxQWv0QN2p0bMW04E1ghu/qeU8J5KkTqOOOo4lddmvBZov0xcO6yId/cu8l+4vG8Q8Uuse1/60vEPFrlfqgxnmKnXMG8UOE1N35AYKPa2v3p6WQP+31bQeogcPORoA4/u+I5cGhDWlDFr0gM1TWWeNvqQoCd23Xg2JB6baabQHwn4+NIOPyY/k2YD9lq8+C13fWG+1eDhgWraLx0rLailtcjjRDHnDR8LoW9bpppu0lm6zSwbX6L5SDCovmftDIQvV0eoq4uVkwbCmJUEV4iR1M7nck1ZsDCkk6bSE+ApFWJz6i6/1ZjmkISJSPY6bXqqJNkAPX57JYSt5ZOaXoZuvyV0Wy00byUx7Mz0NKPtnkdXswLxqaMTMlk07nry6IeBIqtFrkRvCepxzYNs7xo1nENK9lgutq53r2XF/4uS4JrZ7jApqIPcxH8ajcNgQ1WUiXfVhTPiOldNROdcwiEAU3WFMqGYd68c3LSGCcWTZ+wmDHN0csu5kSyaX6uxKodW75fUZ0xvD1kBzobmYRdPRilDcZ4Qrj7Shx5FLtuEiTccqncsxhHpc84HyuAClB1VV4OF5rHWp7zz2+TNYkAZVcjEHE/s+nxz2MROEe3I8cms6TUuL+VU1fZqeJYXHlDg1u/0IIHWuN1oplE0stIQgyaXkbD5TElMyMxjaKq/jzW707kT6e1oGD6NtJH77MdaRBKnzRWIYEkkLrEFClafFnflq5nXOqAvgAeDgDm0ULCDlFQ2qHgsuqafcdpeZAJyv3oM16yG4QJWOoVpUxaSNYjzkSmg7IRBhvsXXqw9KiuO5gBCXmEveYpxExEHCpy++CIHjGNuwcbmStAuAqYzphSg7lQbGyJ/klvC8R9WEjJ6bcr84Vd8M4K6Il/rM5XmPwrNjLDd+tzR4zHWiefmpFMN9X6T3hrVcc4S9BTIs0bTsesI8DDLCbCQ0VrBlHesqe7JNln7i/aObJAz2BWIUt+XXOoTkHnykvmmH8iB8SMntjKFR8H9CQVAjxwziBqcJ0RhyKOcpwCtAI4hEqrFVnwKiRUFxIiMecxyJWWvztWWt0eYxpos7AWqjSXjGREaPj49AOvx44mC/UHllpWq37BXl7jCD0QdQjGrorod3LcX2chlE7EjvBGK+8VtUj5g1qPYiBAq/IeON8BchyRvN6ei/+nD/QWQi/U3MyWDh3oYQdk/d9W1K6SBmghCuSEaAwTKPE2ktfwIlKfIz3bll8peqgbVPMM7R6vg3AhANSxq0opeYGeVdixgFArJ40VxgKOucXx7R8DGH6sPD3An09srDaNRulUUA8c/j9q7HUfN+rRQUr+hgwrtzgpI7z+Vn0/mGm9zz1eUcV5guW7SsWS9fj4e7/+PW1nZ/qNXoE1bzDY8JNDXQG0f1NLxwr/twMwCP3DIPQMLxGQhpRUqGeBZlg6RyiDh5bxQTMh9p6pkmM5RM1bjGoS+iMWc1ja1D1MhQeOU0T3wev3rdmBYsIxGt59l9dYeHEj6WfYfEPmBE6krAgvM3vL4qx8FI7zvjgoVLKF2SlJpaXhHURaLhaIgKLr777tczxXXeOd47aoNZUqW5xZ+YvSjic1B20HtKlgsM9Pi8c8nb952CAI6YFMJFCGpho6t+Cxsim2IKdzucrJAX+1sEsI+34eKqcnucWlSqCF/5IDknBjXb/VnbP9JgStM2FdE8DcuBB2R8L4/QTPeCZt/ug7nOINRj0z6bgXZVRl29fzKGzRMsX6bkzFbaFY2sSNtmQq3ikFZ2y6S8ACHDxsrgxjo/DBJ1ggzwqi8lG2LkTE0kX+YsdGVJOzv0g5wLsublgQT8QWsKzlUN7BmvkBWxrQg3zKeTq8I36WHS8eNCga4jE1reaTraUFcSOjmeMqfkFAycuglH+49SVsXr+7hdD5qeKUIboMJPpHRLxSnMBqAsMY+8SVwntku2WfB1FlE+HIAHpxgPPU3YmlYdXrOe/9BvlWycekEyiCVJJJq2FTP8tPJqN2gaH5z6ghuVuFTNd/y5mg2qGmC8TZLPZaecajul4DwSBdpSBKRcWcEyQfjGKfumaMHXaLih2U4eidtwzb1od/qOHRr9zuPPZyieOJjrBa1XXO2m9Dp8i4lHMidH0ptLglXoo3/uSjvM4EJ1nI+mslaX/PZcZx0XevhgMLV8lUZadxxroRb5RKz+nDxTzQFYRcGhzW5VVL/UccBAfUV8U+MnK8iNTZQ+VNkNw96DnnLu4yl4A+MtQZyDGHaHkS2ssN4XmS+5PnL8klJVVWyhDCVwf/zd3NGHGKUrWHQTGdDnBCFGIxGgpxQEPJp1+hkvdskoMnH+r+kmY4qachatw5m+r7xtLgjGMSXNRGJwQi1Ss72BDSYx5vLlbuz7m8W2d5S6P7nWDCPFu9zsioRjV8JxPrgm4DmOUy9JYhZ6ymFyplP/hzGXUZxCRBM9Bc9yKJUChO26sNFetFq5ZEpqvYZflkIwlTdXA8ch/Z40owaRCFp/iWSXnF3e2/Az816aSW84OxOUQISbZ9gnZ1KJ6KSAi3h4C/sFBzjEjdW1XnlO6jTd2eYGpn+AzRUlxmJtotStwKnrymudUdXjTg74T5MbSPDaCazp7B1eRZsAO9yQObUyjkAWkFb1+/qj1uTYyMN/vLLQtMk8H1duUKE/VC85ohZvY9Girg7YY1cSthWsViVtXMbkBWgEBgXCi3k0dRrbK1HcVyg2AQp+VtxU7EvXNKuzkx+fgOhLe4/WJ/OqJ3EKyqqdUnaFTXP8N9kOEYtr4d2660aMLZeip/DsW+qYQdFIWQce38s0XSdHySX/GlL9RPtQd3y/GFbX4jyTc/VUJZg5NRAT1aVOgcRa7A1R4zvFgapgue+VeUCBBwoO2cz7ZH6cYJhAwEfyc2zfu1l7PBtIzqdLPgV3In5aI26sEDaYbub8Esx/MBBFfkLzJqhjxvK4UiBtx0FqVyS98P/Gz6q8SKktWvrB2FjyfthF4hCpaAQa2mtFsTctuTUHRw3KDJeCOOqwQeB4Ry0psOaXwp/jsYl73EuFAkkzFc8uHSnMdzkzqkEEW5f0xYRxtcBNxy9i6hfY3BdKhFVDkgGTPWBb/CoTJu7N4Sw44JEiblkepDzuxfAfPxJQmOpgDdLlj463QpWDAXKQEaYVw27CkJukNJX6+ylGvUV5VZi6EVSvvqefg6OuEa/4m9LpyzEn3V6MXRedWRy3WcbZKQjgoGVpByIHwNFjRAif0nZFyv+4eBhwis/SU/CMhiwQbvV8Hm4rtZHufd1am0Nzt/66wG+8OmpqH0xs/2SlrJhlMbgy3AJP88a6gcUEmYneyJLnfrGD8ELkXfF00RrNXtjXglM9bbDvpN7NtljDdbO4eSwwXrNXLwq1EYr+azpEnCqYmfqg4UVw5yGy4K9+SpzVVfy/6EbkSN/4C+9LPeEIlYr4D3pRDFKZ2spify8A73UL48E6xW7T6EwDgNt8Kp6Dxyl9YychHkONdH6ISNa8gcEPHSJGcCn3oDsoKi3vheC+ScTg/qN+r57qsMCWns+ryRgehwAEiLBg09Fbe27xzfDQkevduacGlA7yLHFF7aP9WMVEPptcAQIR7hvAOuNbat72SrQq5R7XS1KaK+ZI9evDarbnAStNmUR+tZvbs75594DR42jiLtuUtSwkYH9LGfSI+mW8yOlTwbDe6gEyzHX7stVNVHtHpWB03zstgISh+f9UU4rZPfhuYig472fVogd02c0N6dghfzMIwZIrYQvRerVibloO95gsCxnjS+JIvTK/oTrLlyhxrK8d3Yd+xw0U+fw0H2YuxoqHMljogQhUHbzRLCOD921aAgMiUBM53w6b+1EiPj6tAJI/GXQ2ULgfm95z/SjlwYMD7oo8XoW09XRQglUH1kKPxKXv82KmXrfxGp63UdUCaheGFMgqs399jXEql5jfZxAbFDwHF5uLcyNLIxK88fsBZiffuvmCs+RhGFjkdpJ5F26xqH3ayaQVHdl1WEeJ1vDl3k4bVTC/1FXbs/nHDxzzHr+y4pdaI8ABhlHlC0TycU8iR4FWz0DoPB8U9+y0/Drzdxx2+1r7sIEoAT5tHmhWrymPhM8oJHXqd0wnxKRz181mJVPepMEtxHKgB1FezySeHrQkmreSWue5rGjJzYa+lijhbIXrcfTY0AQdN3oaxKXdf4UOaZs5n9CAfgrrGQRhW+RtNZbVJBdK/xZ05hssC5paE819E62WSL4Qtc1Rug0bhvy/xwAP4nqCY/YnxtheSC/MT4IDQfOsjlPlHMDvWG2M3qxfGramFA9l+Wj7CBZW2MdpnDnUluYlfFeXi+9SBRLjmIDZp1yqEqjDTEu8f5yPAKqepuirE5NsX+HpjsKbjupMW8j1RP02wm28b+x9HkNd2wDKKvtc+TQwGAlKkET9oLhuZtryXhN8jEy2Y3Vc3mx8tDJfB0NkTdHeVipbOGOR6NqpfzUiDUkt5pYO55A0dp2hl0jKDxnohciUvGX7/DmOkOVoeooDHWhBvQYwArxGrgweGEiwngfqBUnrHnLVmtDyOmPI9E4cmxJlo3Rfx/1jP3ChEP129j9kFgy0n0z2GF82L9PPsuzv6how/TnBgjqv3HIDz2vNBsAiDyk1VlK79td/8cpw/abtRJ47ssMX9PnNQRzV13HcaplN1e4JCCDw+p6w3lXc5rnWua/CttfNI4qIUTd12zkxhtKwB44qAqrj0e/N4GSpYeqbHOSI2wVPIQCLyeg8FKTReq+CTscF0ZiJXIIqPkUT9sN0ptSShYKZmnYwdhhwjPqYlbWcW2yoZof47mKJNTBtFIaio92dW87iL5/SVgUZOWHU7YChyN+iQ04GBByM1OVphx2yhqDt/8YX+UYfXdMYnpAkbl90a1C+9foRDwOTgJyZZZaGq5ecmrpXdUraJEPgMw1cxJkjIm8uQ/tCZsvpbbIB7c00DgzHuexv5QCOzz9TWaKGkb54+sysU7icmJ3Qu0HL77RvtdqTMLYhnL+4raDR8IsIfMAFvLQvy0rkdi51j17N53QrPsWDH6kcQCZxG1r5dR4xOc9cLhGI7kzpSb0khn3WaM+PTv6HdXLa3YpxkbBqVv/LM6fbhXpIlEql9+etqwDWKyDR3+fjsATqys3lHVdjnfR8G9csFv+hR8AXPFhnHmvdprvfUrxHSG07Xziqw6QewkCkACNvLRNRaB/dGPKwU591pa5VQ3w+6g1lUlkrEMh1zeT06D1A8C1u83kpt8SXy08PkVXsapq2uziMRYlgfEaUHjtdRpr26D7NukgMqupeOEBW7EboBl96SX6PJS3aBoWGHJRU8t6emAjlkY7UBgWy5rI12f7QjYiC2snuSpBQCaD9L36Ey9QbocQM3fN3EMchrTN1hjyyE6eQpXpO05KVlRaGgyPPXs8RNTRMLcrmlslmGhobXUrbiJdzug/C+4+YGAi/pIXDUiyBM5kKS0ILHuGJg/uCPDsjL5u0m8defJLku/aqZiyOhxR4xdI0yK5/3NHbQF0TefdNSXMAeLH9reviCkFPrh1DZLa4lYp/YmUgdwkoqsXoHwdosyG3r5gUArAUPfrCYsQBrrDrF8V+97ULnqG5BXjLH3TudkAxTwppmax/2Pf+kTdXeFudCSdRft3mdIU0VUHZDHZJA2HYvmUSNyqN8fyuTnQ4NTEBPFSI0mUL32Rs98EHJH1KjTZ85bUdNZhvD94Cut3OFGWRpPygiFLsrImfbwHAM9LJE+RLJdBsUfxt512BAcEUE7drBvgPf7DaYuHzjH4O1/Xcfd3/8YxchCvjciJQEIJHerx8pq/JyaxHUOlOH0A+XN014bQccNR8iGkCGHlVtVm7cDGGxL5CLY/pzUquVT9rSubRt4Rqxpz1s5GaOJotIwWMl9ybGn3/luZP2KVdjssLHLsyc2V347ELbkA72lqnq0UhVyM8d6JWOeyWaHywfypM+F5BzfkaOSp4ZpKIGhS/Cw5t0mKKh+Qf21rxw1XgCuDMlQkz/xwhXjIaxy7dVfzRwJ+9WUttt7MuVVGaz/Pjp5LG3NzoV45jLv9e9nwwUDsMRSYKl5r85xctd2xGPzEuqJCcYa7JhxO9cWL3jiyOle1NyaSaOV1Hmau0nxFeIEmYGWZak0cA1NnF90YFFJt9+WnoJsEW0znOe49MQoRYOZDYLP9Ize43TRqWkrXo6KNVAA7q4tg13gJflyfUzPE8vZRqcOo50yzAs6frx1geP4Z22ZzwVIfyQvM3X9PkJxx2vZea1A3ViDhJ+AMMqKxM/9YKtdOAB7HIeFge7FCUBtqhDQL4cpOBJVMbUW/XRnhTR0dLaunASrCS4NnuKVts5Tie7R6aCRFtgsDhqaHSseB5Ukoj/aIW2QdIjdQwPKJRgkeXAY72wrqwZnT7mcw6TMyrRMFfrrcIVFzyoIdyA7CKBDPY/zRm+s8FGP6oZw+SY3Ob2ydFvJD8D8UgSKizLt+lYLEBBveQQ+MitGxh2vzE/DjCR+EDLGLGdX8ZEKSCByxrJm4ro8lTQikhm/vjZB202gV374AQjkUalw7XhnT/SXMkdd7k6BGscMq2uHRbuTgR+3xhz1NKAIBdlhmGB2RBdJ0SIqkIqrlUxMwqJQfUHlty7TJb/cUGNSbErXSFXxOXnQ6geb5GN2t0w9nhaWPRs1nTzx5Pn/eHqVWBwvIxI6fHnpVrcF13ESpDwPI4oZLnmdACoAwakx8y9tAxUTckgUGyqposhojG4+61rGoOXySlyrhr7R9jhYIVsDkjzsJZox9ZhMbv5rOAZl3g2KH4tFUzw44CNnxpkehQLQHBQGfRcx4cDobZl8zLXgt3b6I3sCAoHKdLXu+V6DowjgshPRxXMyAD6MRt8yLVPg95EmVD8ghhcYQS9jyIW0AHQLtnVdAu7weVivAgZYLdpNJk90AjM5VUoNmTzCgj8j6FQKt4t2y6X4/RTLASCLpuLlg5r7Fgs7boVyQscgmiDJXTIcz8HimThv3sDHaNjZGWIeb8ONpQ0Jox69dedGMEzg4UAikxYvXx8twRrdL6YzHP5DDoVtIbRz2KjmXMsMqF0QdixDuSUrbXLeIpT1ACkllf6xHrwL9oZTVPpKn23EbtpByRzrW8fi73rMdh9P8NziBrB6WKIiULLQFY4mrlYgTd/Twqxa2AtqfIjx5A0B1IvQTPRgfflJiveWnVapwqz1b2nHzn5Il7fNSIrtDT3XvjpEZQePFLY05Y95U/H6rylO/qWduY8C68myUfwMzIKcuucj6WgyIft+x87Shm7tGZohRxNm++Fe+xZqZG4ThssrWsHuEG0bRCmPRb/EL7qk0BduviDjFrFwkJEVY4MCEKEUX7pKGTPuumBs0b1TV/NFI9dQt/HC1oWSHSfVY+NIFoxtdzL30R9UpDVJMKjOtzRKjpnHPfcz1x+Fz6G2MvsAq0D0hs9czqRhBbH3d/AQsVVYx4i568Ypptjaikt9sUTOSZF+wipBUSIomqkx1d8yykZHuu5unfs/On/epEmvhuCFRYRkw7d0SWIkFP4bnZEe/NOYIMsHWQAeZbOrjNtPyg94MCJ5YeZmazS60zqdNqsMy40kTuGErGTwA9ESrmN7OBjBq6kIbC36vSxWA+37b0boVnmZE4l/FA3zBP8uRAIBo0mGtz8cD8Zsetx9oUr7LVGdAl7mhWM0JhgpY7wHeJU5j1m2EYody8y5W7b6IZJ00H6P50t4B5wDSlOp+eEXAU/jrzxtsXW7y6Z8lmSCBC4xT7Vi11oj3xvixc0H1JB2yfPYAqpC2264x5UfwciN54ERvSuzz84eyhKtDOU+FRqX+O4sZPPruAb5qSfp1y8IftS4ZCP0MBp4MTCQ9rAGLKeutaEmIIXj1/Ro9AkQHZoquQ7cLRqXSC9rNr0DgRAQ7msem0iznXmaB8O36mQfgXlHnMF2sSLOwYFBMsci2jlTGcY3n4/0uhKNrUjQdBMdXaFsfMFd7jtL2Ar4348MeERz9gh41Lw1LybTaMvmyDRRHkBoDHpGvUId4Ke5KoHgKefUjtBhvj/5HmR97WEsylky6TMkh2REq4X10RoDkYhJf7vWSdrsT/EKx+OJDABexjQbPozG2UPJR0jYI/1RqwKwvf6wvGq7gD+tMdddWpY/7Rba+V/4VfRM0Bg1sz8o27pgWszWZ9QT8SKwZ5pyxdO3CMy63cirrQ1bgQ6aKbTTgjUzu77cKKV7xFYdyyeXitxcLGaSRrUw2oD794q/3MEQnQAQGntETm9EdsFHcN/BBmktVUFqruvW7t1mH+yxLO6MF0zufRUyrgHGXLgnSgTS6R5UFOu8msV8uK2OjS+tcWHn2tvtLeeABXqhWXT07gglB27W8zyq/nLJUD0qZbDDIJCjRaWt1d7CiRFUPF86gSaTruoux/H1vLa2OiNzkGmVD4uRC+J1aoM6WGZEbsSYMJ0YbzoVrhmL+k1lUBT7jqx7Zuqye17C0vIxvdqdubr7sdgvqIrhG0+li6Kz8oE9SCNeUqLohR2jO6b6TxPsZT/ljmTPQy1G7yRIn8VieaV1FGGG5rUN36hksPcpL5wloUbTkkYPJqqm/ES9R3Vr8Pij6kn/kLNDujfyviMbOaColFh0sHG0RO7Tfxq9dsUmnXcgsqVjQyp4Q7Vi13lAdleRY75KHZ6ZZ6oqWC5bVqoFgV5vOaNJwQslU4AhjKUl4p+gAYqC1rhjkERtGLIhAqIFXCv06vtMn44HC5stIVDull7Any3ofQlgmtkClSQq35A9OT53n2Iwjyjw/awinUWeR9moVvNLOKgwjpAfT56P3PSOSfvojM01k8O/IEsioP5GEQ/9ngwPH0UMgy6L3ywax2EUEd6UCJSi6xO/O32ACc2eTX6v73nagoi0vlOaNuRy/0J+F0LzHu8chPBgpqSfMEbzC/9q8BASrPJaH9gJzraE56Ght4VztN3ecu6lx1GNXxI/gQNgwsRh7GPMTuai3tzQssGQvZ18nzlbnUCBxaG+fR3v0dv4wWxay4sqlH6FPDfxoAvym9MtFrd+bW88FivznuwKr+7c6UFif3GhfJbZypcwkTLQ6XKL+RCyJzcDQ0HND5h2pHt+xHfBHjEty5EPklPXbkwYsnC4+DyQ04f7ZEDcUaEuIP11++wjemXaR38L44SZv1b5Bdlb1PfEYhAmICnc0TPLV6D6yv5SkksnY9kgUh8wnGtmhO1J6IWtUM7M6ln8D5PcIkj8HOJya7J8GU/d9cR2zR9IeOwM3Dma/TDVn5ePYr7JcwenYl2J7JtdJueQ8i9DuzUP17iQ810C+s1pW58YhiDvlwGwpJ7Eom+aJMrCjnz235PrLFyi1dpi4X6sO+R2Y5gOVZ4ah/x0nm5IomS9kDEk5Ib8HltUrp852XkQRuR7DkpQZPOq5P2Rfr8yGuqBgAEes+DJcYIP7DYZmQQZwVcvz+DsNbSuQiK3OVQNLH4xFvdRjeQRtjKc6DMOaKcfziqWDjHSTyxgrXGHhrzULCwBONXy0nCfZFVcskdB+gnW98TMSLZxPL5nB2DLpElnFmmXXK94oB7IXFvlZ1VmVGzyL/hXoZpl8TeZnqFArl4Q69TusURLVAt4efqdhbxY+M7ON23LPdKGNt/NRN/y/YsH1db1Env1XhKUKh/NzhfMjTThFYGnhulwyxLDsoBXv23i7IsR06uvR+qXdtoKkzIwG/ZVDL0yuf0cJrP5l+ZE6QYPH+K5hRApaW/XGukVnSSbe5qyOOKdyL0F30jlgHc+OAlhbXKijkpulFVs4KjnqQlmruM03BYqJsARKzzpYsk2UKqy43gN7AiBkVUz9tOlaxcZWUuk8XalUs0gJEQMQ1Q5qm9aoe7QpKOkd/gbABSKxLxYIm4AbGHcN2JpKZGojfCOQBCnDs5lTiwNF5cv+pVYpQl48/MVwHdYEt26rXfrgBwWM77CtvyrtKz9fgPn8s5tPsOClNXWowOaX79vl/EYDVxHfUk90l8G/e6/jKc/fFJL6sl+Nkg9fMCocHUfeBFJ+pLVYqg8geZ/Oa3utlGejfqPgb+SCeEjTiNs0ViYT8/KqCJS56uRDZU2xJGywOhWyVeIakmsFC+cvsLrCfGoQWiH3AiUy78DPHC1MYILp9m0MGrRj7NdQ2dJgtV0RuFVNFQL4qkhfGGBOi0DQjnf15h0VvUm0W4YJ4+lqAr+cZjKvVZQyX0d/1MGYGCpewqVIpjN6G5K8BoFkxrHZ6o5J4HcB8Ql4TnWrQE0bn1y/Dza98MudU0p2LzSV3A2yXzBE6x+9dCwtzIDOzKdIHSDYrkoE7WqLY/7/V3WAd0SqzJx0a9p8TwtaA9pz2GU0HTSeKiB9RoE8f5XmvPqlp52sCtAf7iDOYpqsemdBgnz3BW7Bw32CjVfj/+9T5g/cQ1T1PkG5ejc+ySdhzW7bVjOkSnBqd5qMGlwD7Kanpn89l16Fn/spUzsJ7RbyX0xL4ySe+Ar/t/LIYtD5mVWCuMBCFAFh4D3CpbuEuQybweg/omcobzZKn+MoL8gC8JkfL9Q9vh7dfwy5CdfaAdQbvzfUu0T15t7egeScGGK3dOKUTCX9o34GMwE7rJCbrfxlAIXumPGw5T+aU2+ZEPdY9u7QxLCNRIcLIBLOeuYbw9SNzugoiC5m+26JOOTQgwJMr+6vKh8rTw+X3nnlkCvowK5ddseZi9bS+Yi3pHv/nh7HaeDuRbQE4h2GI9ooul2DRTA6F3xOshMsyTul5sCEcV8GWxkyjSItebGzKbqjJE/r7WIMO/2wxCRfIJegO5cbhX0UU5zixNqfbT6AJ9+R/dnnAgHiee0OykRXgptgoqv4c2qAj+nv8w6nM9ooS+l8ws/40Z+2tGbX6bZynRQJrZDA844Si71Wz1coXUwdi4hwh+tS9+10NgKZqBeYTSnx8flOBfJRVplzPYp6IJPiSmVAk82x1xd7zpgFtNuI2E1v6EusjZhN7qj495/sii5hYre2FfzalsSmSLHgus4bS+5tCmHFxB2eyj6JD35X3sdTtduXB2qjY7m0KfQa+Dvvgh1d+zc+Nim7ZWCIiht3KsEvzqvWv1s+9jrTQIhGuBpkj3Qu2qlUjm9NuYD9rVk7VN0bp4nQgRIv6+DYdYsEEgbCe1kowtFQ4XBdNUhgKKOJWjNxFgTc73LDO/KdYCChfHhArvAgmH9dz9QbeS9Ln6GHwvTPOaHM6fi3JRtAjITRp9hJGLVrCpOCnUhkGh2gv+LwwWscPlTW0Tyw+N9/QOGR2adr2uf8e54IncDxDzmCnGfaBn6arNouu9haTyvC0bPCLjOyLtdLtJm8y5H0DggJtVialyXp/KI0TMhgN7Rv9aV33FZ9ZYnHBy8+UwMI2DsLKZY1wX7WCHwMvf5AyO9Pvg52G+EdkzQnEWCKZFBLXSJ0CFqk3sNVnAc9Wqaen7pv4e8uj1aBdGR9g0GJtp7640XowAAXerHrLXgHuOBvKDsmsAwzePCir1rtDuz0aIT5NvKgMys24JqHTdZix3ThfFDHOVRfy8D/XNUDvxZL7e4vLiFovpVQWGwYjhg7kJEnFQo465rdhjeTnwqypVFagyFLu0S3fKf6bFkModrKirqPvyTmC0InhKyKqB3rfLQ4/8i7LfUWqpO6+M2BAyAN7u5LU0TZrEfe1+Ydb0APZgVZmzZ7E3954syhTPKsjyrRSPVaQn2+3M0BThq6M0rlZl2nT0iReM30lCcXVcAwFGbbp+5I/qiG4LLOR0dg+fkB6IBG7HVqhbZkrYgYUDbW8TRwBvZWJLGXscPojgFbf4zfOIGbNL/AqNDrzH4D7t/7MTZRdDjJXgHQM3uwVeFT/dI+cF54k41haV93huC50e5pl2bpbrjJQFlB2y6/0+mvxxs5YD36s9GJEQKt92jlNNvSDLR5iIEVZ/6S1SpjYtXUv5AnhTlRnpMlNc012RmDYRXguHeNs6sB6wQrn+J7jXPru6nLhSGneKN4PW3VlnHFKxFR3rtzP/bgId34dM4hz5GQQihHD1sYpZaZ2nCsewW3NSBmP57I9zg+fz+HIPsXoK8M1E8uG3IWdXMxskTeNS8iqOUm9F+dXNF2/E8rIx0mXuAp9sL+P74H41zzg56xLh8av85rdw6mmXpGOfa611MMwjoGKCGpSot0gbB/QXaI0lQ6RJnnEAItrbSpS2h/9oI9FZEVdFeZdSPRB5oLfkjkLediUTWNPSy8/5c+JizXkPhakvn3MYmUGWGrKxJGTA96nYV/lM2rgp38rVOmSj6dGz9V/FVV1Ak35SYdK0Ebw9WVexwHmAYaukKNm6+aVsHbiZ26rTL28BAMdVLiHx4c5+ghLvZ8sAqP27Tl09BdrCh9XdUaoHWS50eiqt4iCJ0hv/kyD3cVTO+bKCBqvAEm2P6oMOgjR0fDltREhrhHpihREIiRz4/bpFUtfVh1LJvNEvOlfU8zwTo5QgvnWe7RTxJlS4Tg3Z0mFthgaY6wCe4SZIYpg/LjZbDtBnknSjPaNXB1tHL7Qm0Lm9Vpy6Az08aS0rK7nfKtwxFtiTaMRhJeQa5ObrOmaLuGBsBbyhk0nH1f1xOxsvthvOq2v/6LvmBAIGsvmp03iagCiHm4vusPy3TzGyZFrgak73EZ6pcAIIq33zofukqwHFswslyu5Q8EJCOLE1akTGeygXVT6V1vwlfimB/7FI410nWo9r2FJ6gmMYo8ig/+Fc8XTTm3/bksOPHStjmx/bHmDgKi+ytHNbDecVe/FCNzyPC2eTwM16bwknJTLwIDkzmZ/S2cLxIwGXdy+DyxP0uhiJ27UwsrAj1UzM05yjh6JfQ6R1k8tYnFGIZlUzeguBvx//SjGAgaKc2eaTbIpUafHmSLtzrfnMdHKm0LJG2c0nGfgUyewkGJBEga/Q40KOCXHycC20LyVW7N4laAgJn/XtaN0ALTRlUZh4c5dJx8KGqVNJ2RtujCP2DWmIF5TP61qiMv97wbIxxSFm1nsMaMJw97KF4S6p+ZrYmfnFfmGsKz9k1mlG3+T5zR7Qt0V5Yc/cY4uLapG/0rJr281gZrxcYe3RLst7R5YtWKV1AQf4bIe4PNMz/+TMR3jlNvbmoDcJBeEtP1QEfyVX+S2t4VZJ/cpz5Jcn2sWGOuP89mnkYR7s/+MxmrbnZMJdCv9mO5IUDuIrrPito10GRuTIDDUiag31zV561S57zcrQ69FxqRRapuLcswbJT1mJ2S7GoUO/x3Qy5Nh2Zo7YSop1mvpMw+yxRVFtuB6mSl3ZOkczV1clYJMCsPenv8qUgu217/icwWniBgIado/l95GMBPe9141IxJQbrfIHEfxo0qrSb4+HTNkKwrpFTZ825ZWbvyTv6CYhcUBOSR59yMh89cviBOqiV13WHFwrdBvm98kHKpfrUUqfp5v0kJ4VTSjzNqyumSVySRwvzc/jNlUnyv9WRcFnVbSf/DTsitAGr8fyMmDjr/0zfAaP5eWz6n9sOBPeWvU9DRdoHcsvZTQlq1Hh6lhVFJCe8cKbVZ3oSWFXrFnKHwYPg3J7lwtZFuZ8+VKsEmkJUfq2RmOO5edXKBtbCj2V5jA4TGNlaGmZ/hSo1bgDcZ3YQe0rLivrKEEYf+Bw/7fjFj5210Y29tRUmsJ0TBfY425SlIry9Ty8cDe4/tPLA4BNVrZZy35YkpQ6eKkBLQOzcVMioO1UInpoLMMJwuf/u0U3dFssJI7jTPmIVxJBWSVghPcujKigwC/wrIcma9m0cWaUya1Schq5UxIiKV5punEIq3NpAsMRDo7crHC3/Ozg1nYhbISwfQckIUQCs4KJv8RxGAlQ8mubvhE9BfEaVUwaMNT0nqNe87uqXf5JFa1FowSeAW3hb7ugWMCBN6pvUFdz8nlnYDa580Gr3WVaFMAD3XSJX3my/eCDjmU0xt9poSe67K0cEKSkN2AyzW8xPwZdsdtNeQuSoQZ9CScgidmMZy1PKYiDN6PGr6T1J7PTGi3mdUKWxPwml4XxNvr4zSzIJe8+DlhixAMwXVvPYfwEHBq9CdydqMGY7O3XYrhLiPHyPfih2MT0P+QyRTwRAp18P+bgE5wNxrBTONJbOL/aLW2SC0F5BI2CmcvswbDsgPnPt5Pe9sAA5RpewBtiyd4sUWruscHBnJ0yrXV24ZbmjxGNA1wef7GS93w7hwPZ6w5Xj43TZLxpCESkYQ8g48kMSTuSyZ8OKcDdFhk5N331mQebQa746X3O/6hDP91nfHrxF010HU6kCnY7oIo1Gk3hmmfec8f/ZIJZy6j7YtFr45OlL2+tS60Ym0Ph3x3oiRbxMXz0bg32LgjT6P48hl0uncIIdo0DG7y9cAPMjIHQUaza7FkxVUIw95+TXI5tlzMht8PZbEOTeT4NvFYK+9pa1IguxX8fZ9Ayvh+cqg8XON+DJAm4iIgaSqfSgmt0Ul127soUWhraQf1Kfdp2AU9dtYNBLn+4Vvl23XLev487AoziNxSzrdc1Mflz+dz3ORYeOI5Bu1VGFg31vp/3Y1AEe4xoNTMjLfQcf8uxarAt1/UJ6xhP+4fFpZAAcW5t0YgUdB4DZWcvchsx3KI2utkZlHLUyuIVrK0iyYAzwaNSUcelUsy4i+vxUvGyw2BdklnKRiYinLmQ/58HM/ZycAJEoTUQ9sRoDz3L7djz98E47Uo2dq57s4OaoV9Kj8Pg1d9GXy1Sbodg0CDfkyL+9SaebejjnZhUG2YS0j9uHhomNaOcJRzk069FJboZORPcrgMk24rfkYSxEfwFo04JZrZIIz2jU/FZ2+bhn0idFh/oDE04c4Xb3mhHwR6jYaCN33TtJMvV2EYlv/44WnNPoy/LHZmESvgSmNZzHOHNrhuOfvLfKvxlv/1vV89ZbU+93oCPn5ruMLIaTxVdY4EAsSfaR52j6e+wn4vLTc3Qv+lzL7xz1INx8AZvEUvEr5vHWnfVTdM0meNcRqB3yuQ6QQqiE0//2HdszxvfwRqpIWsfijq/QwbUHwLWZPvPc170d0SXQ6EccZ86ubLzu0KGcgzseqQ96HnkCbwz+I/3ZdgjI6esS3QoiF/Pfs79HRh+8ByP/kpfp8BYXRcRVndqSdM4guokkGdFtSmVeLBF0ICsNHBfpS0zQ2gMQX7Ka4ZXDSfKI6eoEri8zEHI5L45OGP28cIAiUb8vONlh8rEFLEnQ5urE/ElzeOw/KYLVbM1Q5WKE4uyG0cKHB79Du1YrVVzGFX9HqrbpbZT/VJqdJglwj3agt4rmDrgYlQIOCshzIf5+wC5GezoKnQmjGAEy0o0+QpyaA9JVXOnY/s4aOlT7dFeu4rkEUqZR/StFjC1D6b2NdyFIHN7GZSlJ4Pwov0V6uh+Q8XNWjBewYhNnQb2X2PHQNbHRX710kKNIzq9q/AAi+i9Vh7Bf+R84WnrJc1YoyLTmBwlZRNZSGp5PQmNXgnKtS1wVeEgls4W/3WZzLroCV53VFuCjgbYKyzzZaeoczXFm3Ka9DuvDQzNCmWhSBJkXYUMqWSXEJyjvCWtRgjyRiuFLfbtwsgqhl5PTBG9X9Qthcy2Dm9KVBIQ8CzNueKW4U1+yB8fvLXsEZgQ3bYaI/YEsS+6nvhTFNmschSDYS/KNm7FWKPS/boKlv+FYBOk2LytX1ghzP0CS0Z4FYskmZ7uV3zEsTLhPKjygIZ3p21ymyq+zOYSDCBdMha18pM7EUgT0lLCZuNyudx+4swmf0IwCb+pNSFBNVe22oPu5AM1d+D4rjQXX0DppdZS9o/Y6Lm8hp6YmrkGqE23Vuq85jt+3iygsCgdKNpr8n9kj0ZlOcvDkreauyGxFD1IKmgaaDpAlwKWl3DocTldroexx/Zkb/0Hr/6SmRSfvM9nngqOJPWA5mqvS4WSyKc+9fBQvkHqEMyhiUtjuezTwf0sww1qz6AUfv5vyzTQ4EZgLZ7vJKRrL0TGgrhK3tcKzvYw0JgHUcBSdd8pu6sqdcf+CgOj6/xNNW3CH+XFaF3znvF8jOO+qz3/ibIYRs+bg5/T0Hr27UPs65ID6gfA6QR7pePZnTuJOMA2QemSpbpfRz4Kt4pJux/Bmzhb1xznom2Aipi3A0QQdsEn1zUvP6KwUQW+SZxBDk0JF8Gbrp+dG7evhB3iIM1AHg64XMTYSsGtMRcGy4tkyIqmkL2t1Rwo3Am1QOhZCliwLb5DYplRjJp1aG6BjMbhJ4zuSANH9BZ81O8kkhWaXYy57uMerXhHZ7X3QFY1ui9X5Vpe2bAu15WercmMIGoOb8dc9KPmTl3bIcmQL399wCHG3oaHHfYesMOF3/92fm4+05LjxfopPfiM+mPZQ65dAkFA14gZtI7Noip2Bp3bSjkSCnZrXg5WLAjUMW3+rdVv3TUv7JTOm2KnkDJleid70DrcpBNa4GaRKUvb2IuxFZjCz5M96sTJyx4gqvzzD6QdIX+Ao3aGL4uJ8K2pkvYan75ELoC+B7SRm0tEX0t7ediKFvJ342FlZLjZgjYyVobDJUk3ythunVVgdiEASmxD38Mrlp8d488IEnpZvE4Nstj+EXMhZ5T1+JQIK3QKcNj6Ra35SnYWPYp6lUaLq+35acsj3mKBNpOnM2zxWbyaD52IJLnEUzJl6p439C3e3N7jVvFSy8uXET+me6lYFqT7LObfNOjHUSDCIKDBnUe2WkqczMTtGTKrx6wgxVD2qxiYwkjcoic2HWVopmlIbVcRjOchaTtJs5/6v82cYnLefP1DUddv03nn4CVAkB0Ezyk0Ie1INmpBKsT5s+Red9o3c4Pv24opzKo091q+XXfMgfhKTlI5Kyej8G1f/1RIqugUs8HLzQ/kKGeyjzVDloBT2nznkXXjI9KGc6qaw+YBaqsL6NNNDY9rdAj4/e85oGA7LkIJJPDy1A7JEiM7dyOJzUvLXS0n9d8vuAEatPVMvWdU0z71acgn/W7X87b9w8eIgubflSokmmsZhZKvZ2NENNQBTllLu4/bXnuZMvWiaNXLviHPlN9ei09jkPLrm61FO5p9dELeKUb42uQT0O3KCpBVV5+MgBDgY5bXIt2u3tAb5NWLEj01RGHBGU1mxVxGDu07tBSJ3be3DlIZpAFHa7kmQtnF9oi5TQkdUlynqqNoxz2Vy8iS7n+dzEMBC/fgWzzIpkP9ev7sY+zqp9ZKLJegljVbNkr1efzr1hn4FYzwLBJbyulAm5XXjvgreJx4UZ8F20Rmb27vhdMb3QSbyda90r0CQn/kmCIeNr6UM4/A39DeVddethXkZVSh4y9shiUg3p7ZXGpBn3YaCbhPGB3bUOuDTMx/2jWSA40uzsgI6hnZnAwGNtRLk8/eMHeMfcGmooItCK4A34SzMT8o6vTuuxkaCim883JVJtPdUENJYuABhNnI45LsDR0mTCjyZ25o1E7605ifjvAd+KgIKvuRF8rQtfK4SZa7TRBFr/ePm0QIoNus8vHrtTuZUr5Tnc2gdblgKhjK4wWU/l7AipuMY6oH26cKttfvCHzOsOAVC7jAugJCRp1QdIQfQRAmHV8Mwygrc7QHy6wrHNMS2tsDpk0GFk4u41YzOWkElBAVXbEDTqsgZ8DK6Ayg/wPVH9HC3hlcthP+Z2nHXpuxgBSGh2VJVRG5HRrGT12aTP9kc2sEzvCJ4b/0+VCX1TmMHqmLn3gdOexmyhCpieHxcchz4An6OW3FJrEEjhI62brXcah3YwJIQCQCCWdDU7wdntrJptMj8tN21ZDmwVCRamwMSZnwXyyYpFhxZn/R6i/1Q6kR5+BPNnNJYn46y25hzp04qRMd1303lBh8wtiBBWhiRQNSR3zZpjwCvaC40Ybk9w/oONrPThu/4EHri6PF51O0cBn6nV8VY5//XInCXNTG0JW0hqB4HmG3jQctuj92rIbItz7oY0qze6P4FkviZiFrHBSgDOWyK5cfBZgSXhNxZzaAIHkXPNwEcdEQdY/HeSIkdzI7NjsGn7MqNbE1oFeoY6RVSz3qUxcVfg55g4tZRv85VHrJM00zspXHv5c80ca+Umi4H2QHKAoCLYUYd3CB6LhRU6KW7x54VYcTRIsGuql/AE0QFdu2iopxevUFl3DS7rHk6OeYOQBamwLgux4KU6WVjjTZhka2pA4lvruHBdiFXjvjH24SFy2TpRQ3ppv6fDpaEPSpZ/AjtteWQJMJIFWzoajiSwCuQ25NsE07RUk5Wur8rbAFicF+0Nzn2d2TurB/0Gbps/oB5DFx07gWtI9J+X1SN/JMsHQDPUhymZYZPI9hWYWknuFNTiEqDM+8wW6KGIKauQd1RezwZPce9llRplAbq/CKXWSap0XsF//c6jv9xXu2q91BCq3m2mOvr2Qe91mRz5BS9UN+Ny88Roorv/GRsvwok0gbzzpYlCD55YV47XXjd+GfBt7giLK52W98PsKy0G3bOtw8PSfD6g2vH8yqWRmR+2yQMDBWW1a4O0goD1+Y9nvXuqcks4FH1dZnei7YszvBF+H+1ztqqSvJU2WGrZfBzp7/5Qlj1ok5rIE7e9zgGUDhsjbXCfCSe+qDiy/KnyaILzTPuTQKGzCdIUSTMDA5Rdh31kJyi/HAS4ibUIWgUjA1MOL8zRwN8ZaT61jMkc+zeffyAYIIMFjr4oNgi3B/f3V2Y5GEBVU/IkDvahRg0SvNwg8cFGXE7/cQK3VYNcon2TyOS+b2V0CEtHEkKdPcyRC1uNKhp8e9+y+k69k5WwCS71lheyo92byIgPIqWIwqGHrOEzgxKBIg+lzOovqBQ9HaxgR3UvPJg7Ks6ImBYQsTFpHQkwD3zpNb5rMi4Ob/PQ5Wkgy0HiEwWTkZsFpd0jEmaSDaLnCXFtRDO7unj6hj7C2j0+md6iir1cuKjifXiN/Cx7F7+HlsJWuvgGkmWdzerMyrUO+vENyZHPl3Yw+8mTFEzs1HN/o+Tmwn/eOAk13ahNvUcoSe4/2xfVtJJBD/Tw1lz4oDj6iCx+gPKZi5R+MwYUCGovjTeQ736Oit047MxK39VqYWHgFaBdFvfOKtrnRmejUal8NTVyD26XEydgBMPnI9C3TIKHqdel+FvSNQsXj6xq+uHMFJ8mB1JlZ/0ISC138Yh2jAEM3zmMhWKzCkubisCRIHZfIxhzK8BHfN0E5gweshBFX6wpq589B2jE6Tv11tdRX1BO9IcDwS5kf1AajyPbrgaykO1oK62f6cQLJE1oo4/W7JQyAQI9ScjwsCTReD5ZbfGiPO62WQWMtDl9Gji6ufblO8GVUA84JEzbXpVKzmkVH0qxyDTXdOgKM4vGkozlc/RY2jxh6JbI0wHgxdIP5OFOiq2C0EB/JrJr/9bKAVEPuTQiLvVpdaYHPGF9y0/cKejDejBL+fSZkHyaDbEPFWkAK3PJIukRH1xgBtGyGw0i9gphTzXqTFyRqyPVU5trV3ORkS6692V02txLNKBOkQTpZJlcLzhHq8ppDUAPIGtRpwbB/tPsEEG7x4LZ3VopWyG9g7m8MZ1Q4YAwqr2mA5rTCVGSSmiK+Ka5Ml0F4s5MnZuKi1QOC7f16Yy6D7XmBtZrsNIbKsbJyH2DLvqBkQ1iWO54d/Pq+ZRLudKwtOqLegUBY6Xk3Q23h3p/5H+tO1zWYl8zGXwVi8urjF3YxRAcgQbIbjyNS3UeB7GjT5tM3BFtjLoRTt8KNnkJzzs3RIXf/MXLMhTwAdwXoE7By+q+gvrnclN6fR0SBUPlYEK80f8JoIB9KZbX7mfpS8gNCDmqSPB9+vnXM1mk9QedLYlNsfmzG/ZX2PTmv2NzBgao2gyLUEM7iSwhEx/UUasedDS1JJLyFHeO5wpkq+MUOMKviZFreKyWor8D++gvLY3vPRonJkI+ZTwYesiIUxtbMWeZVy5z5QY4aBWnwIEfqHPIHZUe+j2gSRJfBcqznrNcr9O9QqZfvNJCjdAvkl89knEtgP50VFZ1ubD4unxWxqssrXMLs+zA+UV0oemvh4y52LnbIUPL5HJsBdT+UbZ9WcUg/LaR0R9yZz39u0dbLITbu6cdFGvRg6t30ezNQeQnLzo25Pc9I68o0BRZ/H2IBhuR96ZH/RYwWlfpDS3PHYoNOrLXdfDBEuqKl9PPcaJBXiiq4uqbTL/GGFfUbDswuFww5ecWNEeP4jjIous7jZsSboh9sQSilX8q4De/lkb2c1mcEyQr05yT/Ll1dldytaY0kc9B0phCQVe2JXVmEZZigzIVQ1iaMzKHH6TmNdyCR+k8M7rrHbPOb/Mt0v7i75Jxx9j4UhmeZUGYEPjv1kr8d63XEI9hCvHwMen9Ov76VCpYVH3JEDsOTRHz9nNapCmtdoYuUyZk/Whk9J4lLsDgfJwKYH7IZ7GRf5TB+j7bFBt77Fi1VUzuArl1wtWfCLNYK5bg3YkdoJ0zMGuvUQzB9F3/e//YUwcx366Ta+e+FVAhj02p7n8/mTsRfjuIH70ebND/yOvhHFCG+R0GHu8n4L1Lt4bBbzR68dA99K03njQVc9H7IDfwi5hwkXPH0iOspurTallPO3TNJzAr6KQPg94g5lCP0w8lwPN88kuU6cZr6LZqSmGIraVHToQ7+VbPMrGq3bC28G5qLF+zF02KkeXJ6Ca8EV4nsmAxGR0CbiXjJJhvtZxyGY+ipUU4BT+w/y2eFoDvlnsAsNI3Pwc6UfGR6WPT+pDR2g0DmMLEMy0lWtbO9llQ0SDbP3gZHdi1C+i0dc8VHPZxx/kf2r+LIQ828IKqOdcUL3cHuB5J7p8WW3XfNck1Uj+Y5f2iKMXsxSL1LCH+zHUSJ1fwOjEVhsIa2BDaKtpnRN0cnsGg8fruojN+5lqy3+d6dmJPrVcLBB2JpdpFvgknt1j1r6rq4Y+56oepAOYOwCxdn/DnjhApPWGiYqYWJVZqUIkc+omo+EbwiNs/oTAcWW//qyqOR6wBC6m6tnjeU4Zo0Ko/BzWgroLCwQ5H1xgnoLUfWUUkld4aI+jXr63px10iwwelBMkLZZRzoFlHNxXZOhIP5Qd0lcAJPhHAb2TWmP77SHN4sy/jwEid1eErBXhJmi08uUyTFlV1QZCOfUms/wQS2KsOTXP3Osao7U74WFmQi01D+E7cYoroeU+untDeByuvNTpF8SRtj0HXWUdeiq/vFrl0Dtl84nfZkApDcd+FoSGrKPnu9++86i6GppNnXe+C3OkcCr2IqMB9rlHXlzk0ROPG4ztIZQ/1F9cHKgiwwuMqWu0FGU4nN3y3JGU9wm6IAU2ThBPRfSCj0S2BlT0By/ojxyHsqpDU7bpoHyX9Aj58xVwXumaSrlqoTptJCgO2G49BQDlaSvJcV/HWRyWPgc2nG1ZXwMrG4GkB4dJQHWhtNsqk5V0hPFveDuwqjBE9QAJQHsWG3nqp91vVaX7fKIavvSOsD3Jffnm1ddkJdv/1BEDGSrzFQABMehh/ZBNW7wdpnKscB8cLTjfE9uaLNcPbH/jhXEx7+h0IlbFvL0aOSkBPmNbARWjtWVFAXJ3EegjOF/DdVIH7oNTEtaUo0UbKQnNmzi8leEA6wndIIunjGSS5LUzljG7T4wmNY7xZjXE0dJ7+h83bivk2ph22IDO5M3hm2W3rs0qI/h0qaKQKbHHzamCB1fOXQyHbMRu2qWIgriUp4BnyzS2590WkqixrbRdcKqNgC0vquzesGELIYL81IVM2gv9XgoFb0rgJO5F41mvwMKEf3xkvhjnDr9dzBOmsLM2pqQLpUzyAEG4FSeFz+GnFqMLsnEtdqyPWkAhmF5IQccycQ4Yxzot9jjpqF+aJTHdekHQpy8r4PWgwchmN3Rhz+T+Hobp8KSM4jymreFHS/trxyYApwAoXYqEPL2bVrA3NSN8j2Q7v6wZAaFXYgNP0ZJkR9RRK77sX34b9ZRACFfFod1LN1mwa2MmQIUxMS0/fMOPY1CFBX+Q0LhTHXBuhM34BhNy1mZlllkhiAs+2LJjF5aXUs8+P96qAQEpDdNNAcKu+JmjRWLA7dE4nNBo08RA9MB1neENh0vqmDlFyeEDlqqy5G+o7YSjiZscyUhv6WkaZKVZCHqgrzFKWmlTQFErH3z7qxZfkT05kJo9sjaPfrXlQzDiKgR7QcbaBPK6JRMalbUBhGzjU7UskxdVBLQe8rFzVpPKcEkyXUkWz8u9tIABUKOqqeFvhLPq9yvow5c9FGd/llhbzDli64JJWxKxXoTEFSEJv9KPG4waJFrO/jAB5UL59TDzN+hzAzZu9Hns+ImOEoR8ThJovQz0sqghkLxA/YALRHr8Cwj8OZUnlq6NwzQFxUlSaiF5yEkR89PuBPP4e2EAVt+8x6Mw0qirIoVCBSstZ+EMnDFRZeaigCwuPuaW5NJyTXGPFFaHBy+05famHhhDCm4yIICSfwoqWdc1oMV81KqAnqxqTgEDzli8ENTFOERbtYaLhAvMAAWEmeBQMyUpHucgS83KiVQyx89sJJyqOb+t3jiGWxvRBygcDliaQzWw7GZvoRhdFBWOs1rrG2gAuvMBhXYMZm78AeHl9VrxsACVmT5HG4GiTDIE3XPciVqnzzJFDf66KYY1GNROol/2lRPn1Zu4W7GWXlNa4mTG6Xv/f1Jdl9DZQipVNA2Pb4ztaO/vnXH0feeGshzun5M/9BKosu7e3cvfpDmMxP6Sqs1sTBfnC2jtdo+09g8PU77D1kKp9j3R3j5N5z4xa3Gz9iWKtThf8/Zwp4B56RyXIcCQ8gVmRn0gde2LGBcGiRoso960drYcAQ/TvshgO+p4BHVzbtAMwhntXj/qDIHx3rnW+7N+osFIsp+ZHvY2TOo1dkqQpDYqHDJnO+q6AoG7gMrflPJSnLH8RY4fsHKBPxaxCzYN7GuTXEqtfmSAvK4QQ1JK8xV+39S2jvfgMpV9OSuG42Pp7qwte5lan0MrEqgNCG0hBi7PfhRP9KU95xWoVUgE9MvUtr+o4xx4jVxfuWZc18luoUY8FbN14lC0/Udv465/ixN6gAq304d1WuBTB3UKyhpaOBj6W7oyfNqkCwYfTemXKnAXMDQvgsIUDRwxPaatMwqoAFdNjITrvc5UPvhfWfw7/4a68MYN0V7c3v2QvnOgGUWtx8Hv6csJmE5R49uO+sFY7ASjBbtfHHMmdYKJ4ZMZJO//YHafkZySwhHuqBHHTGrMOCtSgPLI9R8o/1Ei6m7oP+GNVlSChcA2Z0hTd02Ka8hAu81ZT27RhLWYFmPEdVNEqtLpOt4e1FoVQM19vW96AtiLlQx29kUdHuAs13zFidMaQiRLyUStuAgSD6sHGzqTusbu5fWmUvIi/h5FuKFamyXtgW04plDQxveKN5J5YDJqgcoMsZqkA4NK8TQEO042C6os7NFmmWpxnZ1AposGw8OnwlfB8FCHojaSJEV/k94g4pHZHwL4YFE+w4IkGG3/YF+hXq9GgivjAkbHmIcocHBqID/Ul4kSt/+hz5YQybFJcq49VuDHnkUgfzlPNj/Rx6VTkojbsVzub+mnbbb8UteSGu5HALYG9x5Vr6aL1otu6J1aDFJy0ipwlzvGnu1A0A9ICM7r3T54EUu49hQE37SvomFx6dBEFDpesp0XMi7qyo2WHCd398MpXmoKP4s0qVE+4LBWsJ/C0mJNAUHzrYuMnHtCxP0HxoaG+1dATlFzLv8hhBoR55WY5W238QdhfoSkD0ZrNssf3vZfl0LCD+nklcCO2emV3r9tBPxsO0CLnhcPiCxNWI4VjQBDkBzEfqJVbUGHsljf2ZjDnvPM5FajKsYJAESCC5LotTyuIfjLIFPdeEynl3ykJtuTpNni+cMsekpbBVKy/Hs89EK69GQ+Kwyklt6knqcu+90mSU/BjVGKsspgCTZSeVjfI9m2Q7lFZJmbJRvuEXkvbxBjxM4Z26O0bb4q1sn0CunbrFP0u6RM12IaM1n5eLKfBCyGpVi9UtaUGphMEpxCQy4rL45OhDLXyiIwDmMd/5roFt7W4vCHjU1io+NTQx17Y757l64DMHPLm0EETPwY86o6mgzYC30lsuR1sj5W58ioAILUIW8Mb4MKPNxGcNvv5vMEhHq0C75QESguFIlgU8bQM0PHQMT80ksMdvyfynLZFT5L08ptg7ZDpEqAhYk3YAfiTqLfji9AjGd8eUF8GvvrDoUAB9NBiZCzW4TdKLc5Wouimbsc8eDiMWSC0wmDPd8qGD9s7Hh9F+txKTWaHGy9K7VhEgxbctBmxxSovUAyVKRN7UHg7qoGzo8VM56wSAerHdGlgbf0ZFKyAEcSInGL2bAUxOGTfPawyVyBO456Ya0NfKf9rrtBQv4Y3Gzxv/5mVeMtdgYj8UAYmiEnh5/i5663U8Qynlq23Biho9M07Upeu5siTZo/4PXgzNuzq5KgB4ExUnCDJL7qMsW+N62JoJwiW3B1Pvuo58AKSgZ0RK96ILVCE3sKbfN4uep6I5FbUg2zgJegYVIJ9nRk617/xJOn7H9OenhNahlZRNB4WUiraKylQWUN3dNeHnh0Ssqd0/IaHOl/jP+vGZ+oTouLtGjynzCOjW10Je08mpimyl4uVQkQkkOkekp9kk56TMqz3/DOSVpQvlAr9CIdSl5WSA0vVbmgsQylZJ6uL8+4+KkZoRJMsjFlOMa6TRrxofUkcNjtY4yP24qcT+kDxq84UfD2tpB6K2bvSCVVc2JmcD5NUo0b21ZqIP4tOdWjhgVTrnpCB109Gj5nCkjOJ3zY2PjW2BKSbBGZgiTxn14ZOcNyiAjG4CUb44J6PJXoPLspifeZ5OpjApymrUAfNN0bQU1e72tsHPqMkmDp0XOnEgBVNwJh18Eg+jPB9fBq4ZetXPvI/2xca6PXXxwbHIgOWYAwG4k67tBRl06J576hz4EwlVu1fCZ55UWVaQPQUnTV7E+vektypP1Wjz0gqyKvLxK/IoaalIKF4TaAmBm6hi+9vHIhHuA+2U9cESv0xg9GNH1xB4HAT3AQkvA/PauM/G4bImtcIRzfJGyaTbx2WxAjqkaCQyPmu/kHlEGRyP0F+HPY/CrbNkpYdLLVMRoU34XxS3a0Pl0D6H0KLBkcPzSr8S9bX2kYmHbc2rO9Nn1foX1JIeFui2H/zoW4yMnSAl48mtpNe7xIIRX8sDl9+Xqh6PxH22e8eSDtjyByF9PEaUPE6DeBpLlW73BDoCjv6GnQ7lswhuHIQrKyOdCs2xTw8hSx05FYLb00NalvbfHc3N1LMd0HuOhhutYLHGpggdRGkO0GJNXeLnBMzdDumjSa1zf+dzpP+k6/5wtD+ob9l3U7WVxWfJXZFdqPiVP/KE5p1vCNkX/RL9r7rCUL2dpqVJhZpAlFZJ5p2WbyH16QgIHb0EDGJW0RmhCBJGovmqSHpUUUi4tSnihQw28GmK1R+VoU2U/nqe7+M+NK7hfPnRgUaBjiBxWZIJ0YnLLtb5EPCokg3Nlhtn3CCDhBZUvLPqfEmQfZBhLMWRFC2JpyTbOslMtZNtVWTrQ29VwIHKGNYO2y6nv1u35udzZWmeC/iWl/aH5nkZVUC2CCq61Qc1p+5Ev2yWfs6qTf+WjFMZUejJD1JFDx+BdIOZNXcYW3DJlJ+jpKHOGI0bL6dzo8PsDvMqKMGyYF2dS+9YyKpIOT5CSDhDJ8ilSeqB/mEupTzEFEIXcMglCaBgPM0QW/HQMwZVwNGLatUfIolILY2SKXLLMV5TfuTpB5qDCzOZiR7CXrLzdESh7tcOQc9LGgkpLvW/GjSdkzXeOYx/5vpRUQ7uxbI2CrlhRd6UGv8cURkpgTZ638CfEWtCS9YLxBkQpKp6C/XP8+yVFdt8lR/fxPA0DZX3wX3TZGx6a754LfX3tTf9SZtkfQAP3VKd4bokzYhFbrhTtoXGtPiQERO+R4RiF/RU3ncRKdcaoxrZW/IxBz1ZwG3Y3dd1hQ9px8tP2Z7X/7allh1/cuX1i9gMw8SZLLU8TDqkpCsNvok4YwUzZjQB/mVZC8VYbCtZpV+13uX5mD/QZcXDgemaAO0qzTlvgNxlqkySbEGTGfRk00t09oFUNbSMAxaCwzzFq1WfB2YHTymdjrDHP9DvLo+9o4JSrlOe4Lid0TkE0E78Zrtz3a72c8MyPH8uQVtcHAIs4kuw2trhDymKFdFQ9D8baK6AQAr1QEpaRN4Irs7e4eFUWKKhvZUY7gUHLtuf8uR4Pdy+B8CdzbdMpN/URL5p+9E5v8x64J9pFwDX7xRcso7mBf37ahYgY8ZcTef1/EVMBBW8VRPDr5zwavmSyD50cqqnQF31jOwv7MRgvpwjZSt0CLKoD91MrVKrLAZBh5zQkFL/GuFH8qK97vWQFkyey0Fj83APYUP4MwT1RoU9lKQyLDaZYaEXCgtxQxYduaT0HjUREYScn6Lce18cpzD6Dcwa/uBV9phFNOTPnsuCPCjKWB0gF7VeMz1SVdnkLYXeXTvm9GgZsSnjvW6dQgSDB1LDUHwUdExEL+/LVk80vW6XmPFNActp8ZFYiWjvMc6P2OGKubXEeAR48ZsHJ+1txkTy16YLWHSYmVj3alYgFCQNhbry5xGn26GmTFPzbL1K/QoC/+XJULbue36o/pGX9Xh9PUpb2xCmDjDC638vLs8oyr8EaUVS0YjH3IyAKMDKsmsHabJUPvbSkbPXshaEWnwn9aWG7aNLIv4jgNOsmdzXCWSDDxccjxcWwurxmZfTKWz21VCHbNRZGw6scoUKCkV2sgsjcboG/79KxQ2GdGjL/PXCXRORckM/leR0jwV04mRxlDZdllKxKsZp0/lIvS075+KonzbtDq1ZS9huULZ2+Hij9mklMDehi1LHMvEIbLyrlJjW/rAKDPZR7zc5RY7fy21M6UGF4U+0gjgFJGe5yHOH/nlv2lt4bLRe5+w8eIGvXvHAByoS5S8URZDbGIJMN5sitY5WVduqs6qbPOtBufg6huPa19vkbDCeRw95N5uY2vS/HV+MmtP5D/A6RRxsWVPywoeuBmXWjewXTJAq2EOWka1XM9SsLMsbRK9j3c17DORkmPKheX8NrBBUTQcIis1rpLeRnUTLbbbaQpAVMheVAc9UMrFqkj9CdfQ4qYoQu3hFXUU6UoSHMFxDfiERsO17z6ZG1hWDYs/Fz9ukBgHQlTZCGEAafYgdHZurJQYVX0W3VfUFa9u95Xe3F7isug4QFhkE5chWJlzVtAS8MrGFZQMJcwjU+Wdw2xzoHWNopO7cLsDmQfCu+7DWFLfTZQF7efwc6i8HmKLv5ZZ1hZt+Ty8JBz2MbfriiI18fd3y2YVvcIE8fZMrkIBrICcII5GBGz5Ea5tztaoWDySQXuTTBxQ6wAWN9/W/6oKhT/ZCN0+6MawOlJj6SydMIxA9tbBCGgrIukZ5RPC7odThN9QE/kPS3lSwQ7REYaJOSOlOAfNBdziUgFHsTKoAxUue93MRq3KvJ2TcwqhQXh5uwQTz9uBciUSEFKDrb4xEcC6N1s1PE+n/TikdGRmie/lkLu3b67IrgSls6cDnDOV2tZEecrN51v5sP2KduotVk5WMrVEyb7Mfzft0YAyJQ6x2+2nrs3U8eK1HsTCk4cQpaSJMVmhrIehdu2hxqDFvqsRbu0eLPu/f5MZh0QebbVgwD4de8FKQn63sTPXreUR+niDpvnZAYlkgoQmXM4v/yymcywNKwl35fvPgxhhEticSOsikYGUiJT5pq8dqUQnP5cNdUvY9rA2Ca823juwSwMvkoSsTum7hZX3K2twbDgVLU119UzNDqCTtPBZT0AhKhbSfAj70vQbZLjB75kC+yoXUqdPcZa9Wp47q7ldsZuMyBWLiou86kf+1pLsl+zaGksZVSQVGxBWZRn6y7hgdcU32PhQxdUW4SYbVSg/2HlXuvPh8L53DpapgzHIqoIN4oQM5jBK1t1k+cyyQ72bE8M0493yNrVP0m6tNu2P/g/sFFylm/Lve8eguA/ibBeO91qJO11bQVqUuotqiNO8NYcqRIQP2xkSMVA5MP+Uldcg4JwzLAp8g8KNplj7hIUgkgWKSyLG04jY/I3TgcJQhDg1JT7EWhyBjr6EvHDu2SjKzz/iFGHaDbzjdSYY7qpu7v6AjYzmBchkRvjtkuklvN7/GGvYANz1AYTy54AeUpCy2Lj243qfOUR2ahME5ZGbisG3jd4bP9POMD29wPy9PCTXC+0OwiKBxcw+hRKPeokmNKf5H0EVi9Tq/TngxKIwUyiQ1T8AMdachzs+NY6Ar/yR8F9+H92wkc8yy1ndirl5yXYKhireO2U6I4m5XXubJgg/3ksffb2Eh4m22mx3W7wZEnwaQH66Azcc+rYUH5Tm8BZuVbP1bOE8U4EvJYfiOzB56f8ky9zI9evIRYuA++TEwJjeE81BWgY5J5rBvn0xo9iHrgBifutLQF+fPMLEycPmLfOcpYw0UVSt/9a4pWyuIJwssf9xxen9bRS9BFS9rMHK9TcDogsSHUGuJxBD4TasjX8jvIAu17g7C+fBc2KGTSVznYZpQ0NbpCM90ZG9LZgqzrEK3/MO3cohHvXOfoZlzRovvhDU+rGNfhnm26OC4CX4ejExjCKzc4Sl8or4BJ5oiKErbjiK1UXrh9IuKKL355nvZX+hze2j/nKrPjstPTAvaQxZW6ZyCuEJJUyjvxOBK0Lb7o91umgSDpwU6LJsfzwmvBOPuSfQb6ue1tqVv5b8oNZwB72I7Gi2fPUK7/oW/rZhIg353o2zr9uJy4bltT/1qPPbsNdRWYk2CGPqVBwPe1lSltH0at/EwmHBeHI87v2hx2bE9qt5OZmgOGFPCakJyeoCl1AwxZJZuX/35XGA11kEMqpPTJVPtMwG5GNAf/yMFQVjBwECjxi3D3g3nr2vyuaOPdzRY5N5PET9Ssy8Slp49m8JKkJzmdbketYvuFMvcQCBl/YKl/oxVskJadbUI2RTi2GNmX2aXhYel/GPk4zdZ7NiEQNyl35DS2LI4o="
