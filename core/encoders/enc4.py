# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu

import zlib, ast, struct, hashlib, hmac, base64, os

HEADER = """# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu
"""

MK = b"zyksu_omega_final_2024_9911"
SALT_E = b"zyksu_engine_salt_v4"
SALT_P = b"zyksu_payload_salt_v4"

BASE_OPS = {
    "LOAD_CONST": 1, "LOAD_NAME": 2, "STORE_NAME": 3, "ADD": 4, "SUB": 5,
    "MUL": 6, "DIV": 7, "MOD": 8, "CALL": 9, "RETURN": 10, "LOAD_ATTR": 12,
    "CMP_EQ": 13, "JUMP_IF": 14, "JUMP": 15, "LOAD_GLOBAL": 16,
    "BUILD_LIST": 18, "BUILD_STR": 19, "POP_TOP": 20, "MAKE_FUNC": 22,
}


def _dk(pw, salt):
    return hashlib.pbkdf2_hmac("sha256", pw, salt, 100000, 32)


def _ks(key, n):
    out = b""
    ctr = 0
    while len(out) < n:
        out += hashlib.sha256(key + ctr.to_bytes(4, "little")).digest()
        ctr += 1
    return out[:n]


def _enc_stream(data, pw, salt):
    k = _dk(pw, salt)
    ks = _ks(k, len(data))
    ct = bytes(a ^ b for a, b in zip(data, ks))
    tag = hmac.new(k, ct, hashlib.sha256).digest()
    return tag + ct


def _shuffle(seed):
    names = list(BASE_OPS.keys())
    vals = list(BASE_OPS.values())
    x = seed & 0xFFFFFFFF
    for i in range(len(vals) - 1, 0, -1):
        x = (1103515245 * x + 12345) & 0x7FFFFFFF
        j = x % (i + 1)
        vals[i], vals[j] = vals[j], vals[i]
    return dict(zip(names, vals))


class Compiler:
    def __init__(self, shuffle):
        self.code = []
        self.consts = []
        self.S = shuffle

    def add_const(self, v):
        for i, c in enumerate(self.consts):
            if type(c) == type(v) and c == v:
                return i
        self.consts.append(v)
        return len(self.consts) - 1

    def emit(self, name, *args):
        self.code.append((self.S[name], args))

    def _tgt(self, t):
        return t.id if isinstance(t, ast.Name) else None

    def _expr(self, n):
        if isinstance(n, ast.Constant):
            self.emit("LOAD_CONST", self.add_const(n.value))
        elif isinstance(n, ast.Name):
            self.emit("LOAD_NAME", self.add_const(n.id))
        elif isinstance(n, ast.BinOp):
            self._expr(n.left)
            self._expr(n.right)
            if isinstance(n.op, ast.Add):
                self.emit("ADD")
            elif isinstance(n.op, ast.Sub):
                self.emit("SUB")
            elif isinstance(n.op, ast.Mult):
                self.emit("MUL")
            elif isinstance(n.op, ast.Div):
                self.emit("DIV")
            elif isinstance(n.op, ast.Mod):
                self.emit("MOD")
        elif isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name):
                self.emit("LOAD_GLOBAL", self.add_const(n.func.id))
            elif isinstance(n.func, ast.Attribute):
                self._expr(n.func.value)
                self.emit("LOAD_ATTR", self.add_const(n.func.attr))
            for a in n.args:
                self._expr(a)
            self.emit("CALL", len(n.args))
        elif isinstance(n, ast.Attribute):
            self._expr(n.value)
            self.emit("LOAD_ATTR", self.add_const(n.attr))
        elif isinstance(n, ast.Compare):
            self._expr(n.left)
            for comp in n.comparators:
                self._expr(comp)
                self.emit("CMP_EQ")
        elif isinstance(n, ast.JoinedStr):
            for v in n.values:
                if isinstance(v, ast.Constant):
                    self._expr(v)
                elif isinstance(v, ast.FormattedValue):
                    self._expr(v.value)
            self.emit("BUILD_STR", len(n.values))
        elif isinstance(n, ast.List):
            for e in n.elts:
                self._expr(e)
            self.emit("BUILD_LIST", len(n.elts))

    def _stmt(self, n):
        if isinstance(n, ast.Expr):
            self._expr(n.value)
            self.emit("POP_TOP")
        elif isinstance(n, ast.Assign):
            self._expr(n.value)
            for t in n.targets:
                nm = self._tgt(t)
                if nm:
                    self.emit("STORE_NAME", self.add_const(nm))
        elif isinstance(n, ast.If):
            self._expr(n.test)
            jf = len(self.code)
            self.emit("JUMP_IF", 0)
            for s in n.body:
                self._stmt(s)
            je = len(self.code)
            self.emit("JUMP", 0)
            self.code[jf] = (self.S["JUMP_IF"], (len(self.code),))
            for s in n.orelse:
                self._stmt(s)
            self.code[je] = (self.S["JUMP"], (len(self.code),))
        elif isinstance(n, ast.FunctionDef):
            fc = Compiler(self.S)
            for a in n.args.args:
                fc.emit("STORE_NAME", fc.add_const(a.arg))
            for s in n.body:
                fc._stmt(s)
            fc.emit("RETURN")
            self.emit("MAKE_FUNC", self.add_const((n.name, fc.serialize())))

    def serialize(self):
        out = bytearray()
        out.extend(struct.pack("<I", len(self.code)))
        for op, args in self.code:
            out.append(op)
            out.extend(struct.pack("<I", len(args)))
            for a in args:
                if isinstance(a, int):
                    out.append(1)
                    out.extend(struct.pack("<q", a))
                elif isinstance(a, str):
                    b = a.encode()
                    out.append(2)
                    out.extend(struct.pack("<I", len(b)))
                    out.extend(b)
        out.extend(struct.pack("<I", len(self.consts)))
        for c in self.consts:
            if c is None:
                out.append(0)
            elif isinstance(c, bool):
                out.append(1)
                out.extend(struct.pack("<?", c))
            elif isinstance(c, int):
                out.append(2)
                out.extend(struct.pack("<q", c))
            elif isinstance(c, float):
                out.append(3)
                out.extend(struct.pack("<d", c))
            elif isinstance(c, str):
                b = c.encode()
                out.append(4)
                out.extend(struct.pack("<I", len(b)))
                out.extend(b)
            elif isinstance(c, tuple):
                out.append(5)
                out.extend(struct.pack("<I", len(c)))
                for it in c:
                    if isinstance(it, str):
                        b = it.encode()
                        out.append(1)
                        out.extend(struct.pack("<I", len(b)))
                        out.extend(b)
                    elif isinstance(it, bytes):
                        out.append(2)
                        out.extend(struct.pack("<I", len(it)))
                        out.extend(it)
        return bytes(out)


ENGINE_SRC = r'''
import zlib,struct,hashlib,hmac,base64
_BASE_OPS={"LOAD_CONST":1,"LOAD_NAME":2,"STORE_NAME":3,"ADD":4,"SUB":5,"MUL":6,"DIV":7,"MOD":8,"CALL":9,"RETURN":10,"LOAD_ATTR":12,"CMP_EQ":13,"JUMP_IF":14,"JUMP":15,"LOAD_GLOBAL":16,"BUILD_LIST":18,"BUILD_STR":19,"POP_TOP":20,"MAKE_FUNC":22}
def _dk(pw,salt): return hashlib.pbkdf2_hmac("sha256",pw,salt,100000,32)
def _ks(k,n):
    o=b"";c=0
    while len(o)<n:
        o+=hashlib.sha256(k+c.to_bytes(4,"little")).digest();c+=1
    return o[:n]
def _dec(data,pw,salt):
    k=_dk(pw,salt);tag,ct=data[:32],data[32:]
    if not hmac.compare_digest(tag,hmac.new(k,ct,hashlib.sha256).digest()):
        raise SystemExit("bad key")
    ks=_ks(k,len(ct))
    return bytes(a^b for a,b in zip(ct,ks))
def _fb(s):
    s="".join(ch for ch in s if ch.isalnum() or ch in "+/=")
    return base64.b64decode(s.encode("ascii"))
def _sh(seed):
    names=list(_BASE_OPS.keys());vals=list(_BASE_OPS.values())
    x=seed&0xFFFFFFFF
    for i in range(len(vals)-1,0,-1):
        x=(1103515245*x+12345)&0x7FFFFFFF
        j=x%(i+1);vals[i],vals[j]=vals[j],vals[i]
    return dict(zip(names,vals))
def _de(b):
    pos=0
    def u32():
        nonlocal pos
        v=struct.unpack_from("<I",b,pos)[0];pos+=4;return v
    def i64():
        nonlocal pos
        v=struct.unpack_from("<q",b,pos)[0];pos+=8;return v
    def f64():
        nonlocal pos
        v=struct.unpack_from("<d",b,pos)[0];pos+=8;return v
    nc=u32();code=[]
    for _ in range(nc):
        op=b[pos];pos+=1;na=u32();args=[]
        for _ in range(na):
            t=b[pos];pos+=1
            if t==1: args.append(i64())
            elif t==2:
                ln=u32();args.append(b[pos:pos+ln].decode("utf-8"));pos+=ln
        code.append((op,tuple(args)))
    nk=u32();consts=[]
    for _ in range(nk):
        t=b[pos];pos+=1
        if t==0: consts.append(None)
        elif t==1: consts.append(bool(b[pos]));pos+=1
        elif t==2: consts.append(i64())
        elif t==3: consts.append(f64())
        elif t==4:
            ln=u32();consts.append(b[pos:pos+ln].decode("utf-8"));pos+=ln
        elif t==5:
            n=u32();sub=[]
            for _ in range(n):
                st=b[pos];pos+=1
                if st==1:
                    ln=u32();sub.append(b[pos:pos+ln].decode("utf-8"));pos+=ln
                elif st==2:
                    ln=u32();sub.append(b[pos:pos+ln]);pos+=ln
            consts.append(tuple(sub))
    return code,consts
def _run(code,consts,env,S):
    stack=[];ip=0
    def pop(): return stack.pop() if stack else None
    while ip<len(code):
        op,args=code[ip];ip+=1
        if op==S["LOAD_CONST"]: stack.append(consts[args[0]])
        elif op==S["LOAD_NAME"]: stack.append(env.get(consts[args[0]],None))
        elif op==S["LOAD_GLOBAL"]:
            nm=consts[args[0]];bi=env.get("__builtins__")
            if hasattr(bi,"__dict__") and nm in bi.__dict__: stack.append(bi.__dict__[nm])
            else: stack.append(getattr(bi,nm,None))
        elif op==S["STORE_NAME"]: env[consts[args[0]]]=pop()
        elif op==S["ADD"]:
            b_=pop();a_=pop();stack.append(a_+b_ if a_ is not None and b_ is not None else None)
        elif op==S["SUB"]:
            b_=pop();a_=pop();stack.append(a_-b_ if a_ is not None and b_ is not None else None)
        elif op==S["MUL"]:
            b_=pop();a_=pop();stack.append(a_*b_ if a_ is not None and b_ is not None else None)
        elif op==S["DIV"]:
            b_=pop();a_=pop();stack.append(a_/b_ if a_ and b_ else None)
        elif op==S["MOD"]:
            b_=pop();a_=pop();stack.append(a_%b_ if a_ and b_ else None)
        elif op==S["LOAD_ATTR"]:
            obj=pop();nm=consts[args[0]];stack.append(getattr(obj,nm,None))
        elif op==S["CALL"]:
            n=args[0];args_=[pop() for _ in range(n)][::-1];fn=pop()
            if fn is None: stack.append(None)
            else:
                try: stack.append(fn(*args_))
                except Exception: stack.append(None)
        elif op==S["CMP_EQ"]:
            b_=pop();a_=pop();stack.append(a_==b_)
        elif op==S["JUMP_IF"]:
            tgt=args[0]
            if not pop(): ip=tgt
        elif op==S["JUMP"]: ip=args[0]
        elif op==S["POP_TOP"]: pop()
        elif op==S["RETURN"]: return pop()
        elif op==S["BUILD_LIST"]:
            n=args[0];lst=[pop() for _ in range(n)][::-1];stack.append(lst)
        elif op==S["BUILD_STR"]:
            n=args[0];parts=[pop() for _ in range(n)][::-1]
            stack.append("".join(str(x) for x in parts))
        elif op==S["MAKE_FUNC"]:
            nm,fcode=consts[args[0]]
            fc,fs=_de(fcode)
            def _f(*a,__fc=fc,__fs=fs,__nm=nm):
                e=dict(env);e["__name__"]="__main__"
                return _run(__fc,__fs,e,S)
            env[nm]=_f
    return None
def execute(b64_blob,pw,salt):
    raw=_fb(b64_blob)
    plain=_dec(raw,pw,salt)
    comp=zlib.decompress(plain)
    seed=struct.unpack_from("<I",comp,0)[0]
    b=comp[4:]
    S=_sh(seed)
    code,consts=_de(b)
    env={"__name__":"__main__","__builtins__":__builtins__}
    _run(code,consts,env,S)
'''


def encode(source_code: str, password: str = None) -> str:
    seed = int.from_bytes(os.urandom(4), "little")
    shuffle = _shuffle(seed)
    tree = ast.parse(source_code)
    comp = Compiler(shuffle)
    for node in tree.body:
        comp._stmt(node)
    bytecode = comp.serialize()
    payload = struct.pack("<I", seed) + bytecode
    compressed = zlib.compress(payload, 9)
    enc = _enc_stream(compressed, MK, SALT_P)
    payload_b64 = base64.b64encode(enc).decode()
    engine_b64 = base64.b64encode(_enc_stream(ENGINE_SRC.encode(), MK, SALT_E)).decode()

    def chunk_list(s, n=256):
        chunks = [s[i:i + n] for i in range(0, len(s), n)]
        return ",\n".join(f'    "{c}"' for c in chunks)

    wrapper = f'''{HEADER}
import hashlib,hmac,zlib,struct,base64
_MK=b"zyksu_omega_final_2024_9911"
_SE=b"zyksu_engine_salt_v4"
_SP=b"zyksu_payload_salt_v4"
_E=[
{chunk_list(engine_b64)}
]
_P=[
{chunk_list(payload_b64)}
]
def _dk(pw,salt): return hashlib.pbkdf2_hmac("sha256",pw,salt,100000,32)
def _ks(k,n):
    o=b"";c=0
    while len(o)<n:
        o+=hashlib.sha256(k+c.to_bytes(4,"little")).digest();c+=1
    return o[:n]
def _dec(data,pw,salt):
    k=_dk(pw,salt);tag,ct=data[:32],data[32:]
    if not hmac.compare_digest(tag,hmac.new(k,ct,hashlib.sha256).digest()):
        raise SystemExit("bad key")
    ks=_ks(k,len(ct))
    return bytes(a^b for a,b in zip(ct,ks))
def _fb(s):
    s="".join(ch for ch in s if ch.isalnum() or ch in "+/=")
    return base64.b64decode(s.encode("ascii"))
def _run():
    eng_raw=_fb("".join(_E))
    eng_code=_dec(eng_raw,_MK,_SE).decode("utf-8")
    g={{"__name__":"__main__","__builtins__":__builtins__}}
    exec(eng_code,g)
    g["execute"]("".join(_P),_MK,_SP)
if __name__=="__main__":
    _run()
'''
    return wrapper