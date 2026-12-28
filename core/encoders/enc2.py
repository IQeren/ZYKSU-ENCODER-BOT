# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu

import base64, zlib, ast, struct, random

HEADER = """# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu
"""

XOR_KEY = 0x5A

BASE_OPS = {
    "LOAD_CONST": 1, "LOAD_NAME": 2, "STORE_NAME": 3, "ADD": 4, "SUB": 5,
    "MUL": 6, "DIV": 7, "MOD": 8, "CALL": 9, "RETURN": 10, "LOAD_ATTR": 12,
    "CMP_EQ": 13, "JUMP_IF": 14, "JUMP": 15, "LOAD_GLOBAL": 16,
    "BUILD_LIST": 18, "BUILD_STR": 19, "POP_TOP": 20, "MAKE_FUNC": 22,
}


def _xor(data, key):
    return bytes(b ^ (key ^ (i & 7)) for i, b in enumerate(data))


def make_shuffle(seed):
    rng = random.Random(seed)
    names = list(BASE_OPS.keys())
    vals = list(BASE_OPS.values())
    rng.shuffle(vals)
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


def encode(source_code: str, password: str = None) -> str:
    seed = random.randint(1, 999999)
    shuffle = make_shuffle(seed)
    tree = ast.parse(source_code)
    comp = Compiler(shuffle)
    for node in tree.body:
        comp._stmt(node)
    bytecode = comp.serialize()
    compressed = zlib.compress(bytecode, 9)
    xored = _xor(compressed, XOR_KEY)
    b64 = base64.b64encode(xored).decode()
    chunks = [b64[i:i + 80] for i in range(0, len(b64), 80)]
    chunk_str = ",\n".join(f'    "{c}"' for c in chunks)
    names = list(BASE_OPS.keys())
    vals_base = list(BASE_OPS.values())

    wrapper = f'''{HEADER}
import base64,zlib,struct,random
_s=struct;_z=zlib
_k=0x5A
_seed={seed}
_names={names!r}
_vals=list({vals_base!r})
random.Random(_seed).shuffle(_vals)
_S=dict(zip(_names,_vals))
OP_LOAD_CONST=_S["LOAD_CONST"];OP_LOAD_NAME=_S["LOAD_NAME"];OP_STORE_NAME=_S["STORE_NAME"]
OP_ADD=_S["ADD"];OP_SUB=_S["SUB"];OP_MUL=_S["MUL"];OP_DIV=_S["DIV"];OP_MOD=_S["MOD"]
OP_CALL=_S["CALL"];OP_RETURN=_S["RETURN"];OP_LOAD_ATTR=_S["LOAD_ATTR"]
OP_CMP_EQ=_S["CMP_EQ"];OP_JUMP_IF=_S["JUMP_IF"];OP_JUMP=_S["JUMP"]
OP_LOAD_GLOBAL=_S["LOAD_GLOBAL"];OP_BUILD_LIST=_S["BUILD_LIST"]
OP_BUILD_STR=_S["BUILD_STR"];OP_POP_TOP=_S["POP_TOP"];OP_MAKE_FUNC=_S["MAKE_FUNC"]

_c=[
{chunk_str}
]
_b=base64.b64decode("".join(_c))
_b=bytes(x^(_k^(i&7))for i,x in enumerate(_b))
_b=_z.decompress(_b)

def _de(b):
    pos=0
    def u32():
        nonlocal pos
        v=_s.unpack_from("<I",b,pos)[0];pos+=4;return v
    def i64():
        nonlocal pos
        v=_s.unpack_from("<q",b,pos)[0];pos+=8;return v
    def f64():
        nonlocal pos
        v=_s.unpack_from("<d",b,pos)[0];pos+=8;return v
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

def _run(code,consts,env):
    stack=[];ip=0
    def pop(): return stack.pop() if stack else None
    while ip<len(code):
        op,args=code[ip];ip+=1
        if op==OP_LOAD_CONST: stack.append(consts[args[0]])
        elif op==OP_LOAD_NAME: stack.append(env.get(consts[args[0]],None))
        elif op==OP_LOAD_GLOBAL:
            nm=consts[args[0]];bi=env.get("__builtins__")
            if hasattr(bi,"__dict__") and nm in bi.__dict__: stack.append(bi.__dict__[nm])
            else: stack.append(getattr(bi,nm,None))
        elif op==OP_STORE_NAME: env[consts[args[0]]]=pop()
        elif op==OP_ADD:
            b=pop();a=pop();stack.append(a+b if a is not None and b is not None else None)
        elif op==OP_SUB:
            b=pop();a=pop();stack.append(a-b if a is not None and b is not None else None)
        elif op==OP_MUL:
            b=pop();a=pop();stack.append(a*b if a is not None and b is not None else None)
        elif op==OP_DIV:
            b=pop();a=pop();stack.append(a/b if a and b else None)
        elif op==OP_MOD:
            b=pop();a=pop();stack.append(a%b if a and b else None)
        elif op==OP_LOAD_ATTR:
            obj=pop();nm=consts[args[0]];stack.append(getattr(obj,nm,None))
        elif op==OP_CALL:
            n=args[0];args_=[pop() for _ in range(n)][::-1];fn=pop()
            if fn is None: stack.append(None)
            else:
                try: stack.append(fn(*args_))
                except Exception: stack.append(None)
        elif op==OP_CMP_EQ:
            b=pop();a=pop();stack.append(a==b)
        elif op==OP_JUMP_IF:
            tgt=args[0]
            if not pop(): ip=tgt
        elif op==OP_JUMP: ip=args[0]
        elif op==OP_POP_TOP: pop()
        elif op==OP_RETURN: return pop()
        elif op==OP_BUILD_LIST:
            n=args[0];lst=[pop() for _ in range(n)][::-1];stack.append(lst)
        elif op==OP_BUILD_STR:
            n=args[0];parts=[pop() for _ in range(n)][::-1]
            stack.append("".join(str(x) for x in parts))
        elif op==OP_MAKE_FUNC:
            nm,fcode=consts[args[0]]
            fc,fs=_de(fcode)
            def _f(*a,__fc=fc,__fs=fs,__nm=nm):
                e=dict(env);e["__name__"]="__main__"
                return _run(__fc,__fs,e)
            env[nm]=_f
    return None

_c,_cs=_de(_b)
_env={{"__name__":"__main__","__builtins__":__builtins__}}
_run(_c,_cs,_env)
'''
    return wrapper