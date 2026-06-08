#!/usr/bin/env python3
# Servidor de "Del fuego a tu mesa": sirve los archivos y resuelve EN VIVO
# los productos de Plaza Vea con stock actual (y reemplazo automatico si no hay).
import json, os, re, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

PORT = int(os.environ.get("PORT", "8787"))  # Render asigna el puerto vía $PORT
HERE = os.path.dirname(os.path.abspath(__file__))

def deacc(s):
    s = s.lower()
    for a, b in zip("áàäéèëíìïóòöúùüñ", "aaaeeeiiiooouuun"):
        s = s.replace(a, b)
    return s

def words(s):
    return set(re.findall(r'[a-z0-9]+', deacc(s)))

# cadenas de reemplazo: si no hay stock del 1ro, prueba el siguiente
FB = {
 "Pechuga de pollo":["pechuga de pollo","pollo entero","pollo"],"Pollo":["pollo entero","pechuga de pollo","pollo"],
 "Pollo deshilachado":["pechuga de pollo","pollo entero"],"1/4 de pollo":["pollo entero","pollo"],
 "Gallina":["gallina","pollo entero","pollo"],"Pavita":["pavita","pechuga de pollo","pollo"],
 "Pato":["pato","pollo entero","pollo"],"Pierna de pato":["pato","pollo entero","pollo"],
 "Filete de pescado":["filete pescado","pescado","tilapia","bonito"],"Pescado":["filete pescado","pescado","tilapia","bonito"],
 "Pescado fresco":["filete pescado","pescado","tilapia"],"Pescado entero":["filete pescado","pescado","tilapia"],
 "Carne de res":["carne para guiso","carne res","bistec res"],"Carne molida":["carne molida res","carne molida"],
 "Lomo de res":["lomo fino","lomo res","bistec res","carne res"],"Bistec de res":["bistec res","carne res"],
 "Osobuco":["osobuco","carne res"],"Higado de res":["higado res","higado"],"Hígado de res":["higado res","higado"],
 "Corazón de res":["corazon res","corazon"],"Cabrito o res":["cabrito","carne res"],"Cerdo":["carne de cerdo","cerdo"],
 "Mariscos surtidos":["mixtura mariscos","mariscos","langostinos"],"Mariscos":["mixtura mariscos","mariscos","langostinos"],
 "Mariscos mixtos":["mixtura mariscos","mariscos","langostinos"],
 "Camarones":["camarones","langostinos"],"Choros":["choros","conchas de abanico","mariscos"],"Calamar":["anillas de calamar","calamar"],
 "Arroz arbóreo":["arroz arboreo","arroz extra","arroz"],"Trigo":["trigo mote","trigo","mote"],"Ravioles":["ravioles","ravioli"],
 "Ñoquis":["ñoquis","gnocchi"],"Masa wantán":["masa wantan","wantan"],"Cebolla china":["cebolla china"],
 "Zapallo":["zapallo macre","zapallo"],"Col":["repollo","col"],"Poro":["poro","puerro"],"Apio":["apio"],
 "Choclo":["choclo desgranado","choclo","maiz"],"Romero":["romero"],"Perejil":["perejil"],
 "Queso parmesano":["queso parmesano","parmesano"],"Tocino":["tocino"],"Leche":["leche evaporada","leche fresca"],
 "Ajo":["ajo pelado","ajo entero","ajo"],"Huevo":["huevos pardos","huevos"],"Huevos":["huevos pardos","huevos"],
 "Papa":["papa blanca","papa amarilla","papa"],"Papa amarilla":["papa amarilla","papa blanca"],"Papa seca":["papa seca"],
 "Camote":["camote amarillo","camote naranja","camote"],"Yuca":["yuca"],
 "Vino":["vino tinto","vino"],"Vino para cocinar":["vino tinto","vino"],"Mantequilla":["mantequilla con sal","mantequilla"],
 "Aceite":["aceite vegetal","aceite"],"Cerveza":["cerveza pilsen","cerveza"],"Cerveza negra":["cerveza negra","cerveza"],
 "Arvejas":["arveja verde","arveja"],"Arveja":["arveja verde","arveja"],"Spaghetti":["fideo spaghetti","spaghetti"],
 "Galleta":["galleta soda","galleta"],"Soya texturizada":["soya texturizada","soya"],"Pan rallado":["pan molido","pan rallado"],
 "Verduras surtidas":["verduras wok","verduras"],"Verduras":["verduras wok","verduras"],"Tofu":["tofu"],
 "Avena":["avena quaker","avena"],"Chicha":["chicha morada"],"Chicha de jora":["chicha de jora"],"Maracuyá":["maracuya"],
 "Cebolla":["cebolla roja","cebolla"],"Crema de leche":["crema de leche nestle","crema de leche"],"Pan":["pan molde","pan"],
 "Habas":["haba","habas"],"Naranja":["naranja"],"Pallares":["pallar bells","pallar"],"Menestra":["lenteja","frejol"],
 "Frejol":["frejol","frijol"],"Frejol negro":["frejol negro","frijol negro"],"Lentejas":["lentejas"],"Garbanzos":["garbanzos"],
 "Quinua":["quinua"],"Mostaza":["mostaza"],"Sillao":["sillao"],"Ketchup":["ketchup"],"Kétchup":["ketchup"],"Mayonesa":["mayonesa"],
 "Salsa de tomate":["salsa de tomate"],"Queso":["queso fresco","queso edam"],"Queso fresco":["queso fresco"],
 "Queso mozzarella":["queso mozzarella","mozzarella"],"Jamon":["jamonada","jamon"],"Jamón":["jamonada","jamon"],
 "Tomate":["tomate"],"Zanahoria":["zanahoria"],"Pimiento":["pimiento"],"Limón":["limon"],"Culantro":["culantro"],
 "Albahaca":["albahaca"],"Espinaca":["espinaca"],"Champiñones":["champiñones","champinones"],"Berenjena":["berenjena"],
 "Brócoli":["brocoli"],"Coliflor":["coliflor"],"Zapallo italiano":["zapallo italiano"],"Olluco":["olluco"],"Kion":["kion","jengibre"],
 "Jengibre":["jengibre","kion"],"Ají amarillo":["aji amarillo"],"Ají panca":["aji panca"],"Ají limo":["aji limo","aji"],
 "Pimienta":["pimienta"],"Ajonjolí":["ajonjoli"],"Maní tostado":["mani"],"Miel":["miel de abeja"],"Harina":["harina"],
 "Pasta de lasaña":["pasta lasagna","lasagna"],"Fideos":["fideos"],"Arroz":["arroz extra","arroz"],"Atún":["atun"],
}
# generico que no conviene auto-agregar -> dejar en None (la pagina abrira busqueda)
SKIP = {"Marinada de sillao","Sarsa criolla","Empanizado","Pan serrano","Tinta de calamar","Leche de coco","Hierbabuena","Salsa teriyaki","Verduras mediterráneas"}

FOOD=["abarrotes","carne","ave","pollo","pescado","marisco","fruta","verdura","lacteo","lácteo","huevo","comida","panaderia","panadería","congelado","desayuno","aceite","condimento","grano","menestra","queso","embutido","fresco","despensa","fideo","arroz","legumbre","especia","bebida","licor","vino"]
BAD=["hogar","mascota","tecnolog","electro","limpieza","bazar","mueble","cuidado","belleza","bebe","bebé","juguet","deporte","ferret","libreria","librería","vestuario","util","útil","perfum","ropa","calzado","jardin","auto","premio","coleccionable"]
SNACK=["sabor","chips","snack","caramelo","goma","chocolatada","nugget","albondiga","albóndiga","salchich","chicharron","chicharrón","deshidratado","premio","torta","instant","ondas","light","piqueo","wafer","esencial","licor de","barra","saladas","sachet","sazonador","aderezo","taza"]

def is_food(cats):
    c=" ".join(cats).lower()
    if any(b in c for b in BAD) and not any(fk in c for fk in FOOD): return False
    return any(fk in c for fk in FOOD)

PC_DEFAULT="15023"  # zona de Lima (Surco) con cobertura/stock; el stock real es por zona de entrega

def fetch(q):
    url="https://www.plazavea.com.pe/api/catalog_system/pub/products/search?ft="+urllib.parse.quote(q)+"&_from=0&_to=29"
    try:
        req=urllib.request.Request(url,headers={"Accept":"application/json","User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=12) as r:
            return json.loads(r.read().decode())
    except Exception:
        return []

def simulate(items, geo):
    """items: lista de (sku, seller). geo: (lng,lat) o None. Devuelve {sku: availability} (stock real por zona)."""
    if not items: return {}
    payload={"items":[{"id":s,"quantity":1,"seller":sel} for s,sel in items],"country":"PER"}
    if geo: payload["geoCoordinates"]=[geo[0],geo[1]]   # zona exacta por distrito
    else:   payload["postalCode"]=PC_DEFAULT            # respaldo Lima
    body=json.dumps(payload).encode()
    url="https://www.plazavea.com.pe/api/checkout/pub/orderForms/simulation?sc=1"
    try:
        req=urllib.request.Request(url,data=body,method="POST",
            headers={"Content-Type":"application/json","Accept":"application/json","User-Agent":"Mozilla/5.0"})
        with urllib.request.urlopen(req,timeout=15) as r:
            d=json.loads(r.read().decode())
        out={}
        for it in d.get('items',[]):
            out[str(it.get('id'))]=it.get('availability')
        return out
    except Exception:
        return {}

def score(p,toks):
    cats=p.get('categories',[]) or []; nm=deacc(p.get('productName','') or ''); nw=words(nm)
    sc=6 if is_food(cats) else -12
    if nm.startswith(toks[0]): sc+=7
    if all(t in nw for t in toks): sc+=5
    elif toks[0] in nw: sc+=4
    if any(w in nm for w in ["x kg","x und","fresco","fresca"]): sc+=4
    if any(w in nm for w in ["bolsa","frasco","sobre","botella","lata","bandeja","molde","caja","paquete"]): sc+=1
    if any(w in nm for w in SNACK): sc-=9
    if any(w in nm for w in ["shampoo","perro","gato","regalo","comoda","peluche","adorno","esencial"]): sc-=30
    return sc

_cache={}  # (term,pc) -> (ts, result)
TTL=240

def candidates(term):
    """Candidatos rankeados (score, sku, seller, nombre), recorriendo la cadena de reemplazo."""
    seen=set(); out=[]
    for q in FB.get(term,[term]):
        data=fetch(q)
        if not data: continue
        toks=deacc(q).split()
        for p in data:
            it=(p.get('items') or [{}])[0]
            sku=it.get('itemId')
            if not sku or sku in seen: continue
            sel=((it.get('sellers') or [{}])[0]).get('sellerId','1')
            sc=score(p,toks)
            if sc>=8:
                seen.add(sku); out.append((sc,sku,sel,p.get('productName','')))
        if len([c for c in out])>=12: break
    out.sort(key=lambda c:-c[0])
    return out[:8]

def resolve(term, geo):
    if term in SKIP: return None
    now=time.time(); key=(term,geo)
    if key in _cache and now-_cache[key][0]<TTL:
        return _cache[key][1]
    cands=candidates(term)
    result=None
    if cands:
        avail=simulate([(sku,sel) for _,sku,sel,_ in cands], geo)
        for sc,sku,sel,prod in cands:           # ya ordenados por score
            if avail.get(sku)=="available":
                result={"sku":sku,"seller":sel,"product":prod,"available":True}; break
        if not result:                          # ninguno con stock: el mejor por score
            sc,sku,sel,prod=cands[0]
            result={"sku":sku,"seller":sel,"product":prod,"available":False}
    _cache[key]=(now,result)
    return result

def cart_url(pairs):
    # pairs: lista de (sku, seller)
    return "https://www.plazavea.com.pe/checkout/cart/add?"+"&".join("sku=%s&qty=1&seller=%s"%(s,sel) for s,sel in pairs)+"&sc=1"

class H(SimpleHTTPRequestHandler):
    def __init__(self,*a,**k):
        super().__init__(*a, directory=HERE, **k)
    def log_message(self, *a): pass
    def _json(self, obj, code=200):
        body=json.dumps(obj,ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type","application/json; charset=utf-8")
        self.send_header("Access-Control-Allow-Origin","*")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)
    def do_GET(self):
        if self.path.startswith("/api/pvcart"):
            qs=urllib.parse.urlparse(self.path).query
            params=urllib.parse.parse_qs(qs)
            raw=params.get("terms",[""])[0]
            geo=None
            try:
                lng=params.get("lng",[None])[0]; lat=params.get("lat",[None])[0]
                if lng and lat: geo=(float(lng), float(lat))
            except Exception:
                geo=None
            terms=[t for t in raw.split("|") if t.strip()]
            with ThreadPoolExecutor(max_workers=8) as ex:
                results=list(ex.map(lambda t: (t, resolve(t, geo)), terms))
            chosen=[]; pairs=[]; missing=[]
            for t,r in results:
                if r and r.get("sku") and r.get("available"):
                    pairs.append((r["sku"], r.get("seller","1")))
                    chosen.append({"term":t,"product":r["product"]})
                else:
                    missing.append(t)
            self._json({"url": cart_url(pairs) if pairs else "", "chosen":chosen, "missing":missing})
            return
        return super().do_GET()

if __name__=="__main__":
    print("Del fuego a tu mesa · servidor en http://localhost:%d (dir %s)"%(PORT,HERE))
    ThreadingHTTPServer(("0.0.0.0",PORT), H).serve_forever()
