# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu

import zlib, ast, struct

HEADER = """# THIS ENCRYPTION BY ZYKSU ENCRYPTION BOT
# @zyksu_encoder_bot
# CHANNEL - @zyskufirst
# CHAT GC - @zyksuchat
# DEVELOPER - @zyksu
"""

XOR_KEY = 0x5A

EMOJI_ALPHABET = [
    "\U0001F600", "\U0001F601", "\U0001F602", "\U0001F603",
    "\U0001F604", "\U0001F605", "\U0001F606", "\U0001F609",
    "\U0001F60A", "\U0001F60B", "\U0001F60C", "\U0001F60D",
    "\U0001F60E", "\U0001F60F", "\U0001F610", "\U0001F611",
]

OP_LOAD_CONST = 1
OP_LOAD_NAME = 2
OP_STORE_NAME = 3
OP_BINARY_ADD = 4
OP_BINARY_SUB = 5
OP_BINARY_MUL = 6
OP_BINARY_DIV = 7
OP_BINARY_MOD = 8
OP_CALL_FUNC = 9
OP_RETURN = 10
OP_LOAD_ATTR = 12
OP_COMPARE_EQ = 13
OP_JUMP_IF = 14
OP_JUMP = 15
OP_LOAD_GLOBAL = 16
OP_BUILD_LIST = 18
OP_BUILD_STR = 19
OP_POP_TOP = 20
OP_MAKE_FUNC = 22


def _xor(data, key):
    return bytes(b ^ (key ^ (i & 7)) for i, b in enumerate(data))


def _emoji(data):
    out = []
    for b in data:
        out.append(EMOJI_ALPHABET[(b >> 4) & 0xF])
        out.append(EMOJI_ALPHABET[b & 0xF])
    return "".join(out)


class Compiler:
    def __init__(self):
        self.code = []
        self.consts = []

    def add_const(self, v):
        for i, c in enumerate(self.consts):
            if type(c) == type(v) and c == v:
                return i
        self.consts.append(v)
        return len(self.consts) - 1

    def emit(self, op, *args):
        self.code.append((op, args))

    def _tgt(self, t):
        return t.id if isinstance(t, ast.Name) else None

    def _expr(self, n):
        if isinstance(n, ast.Constant):
            self.emit(OP_LOAD_CONST, self.add_const(n.value))
        elif isinstance(n, ast.Name):
            self.emit(OP_LOAD_NAME, self.add_const(n.id))
        elif isinstance(n, ast.BinOp):
            self._expr(n.left)
            self._expr(n.right)
            if isinstance(n.op, ast.Add):
                self.emit(OP_BINARY_ADD)
            elif isinstance(n.op, ast.Sub):
                self.emit(OP_BINARY_SUB)
            elif isinstance(n.op, ast.Mult):
                self.emit(OP_BINARY_MUL)
            elif isinstance(n.op, ast.Div):
                self.emit(OP_BINARY_DIV)
            elif isinstance(n.op, ast.Mod):
                self.emit(OP_BINARY_MOD)
        elif isinstance(n, ast.Call):
            if isinstance(n.func, ast.Name):
                self.emit(OP_LOAD_GLOBAL, self.add_const(n.func.id))
            elif isinstance(n.func, ast.Attribute):
                self._expr(n.func.value)
                self.emit(OP_LOAD_ATTR, self.add_const(n.func.attr))
            for a in n.args:
                self._expr(a)
            self.emit(OP_CALL_FUNC, len(n.args))
        elif isinstance(n, ast.Attribute):
            self._expr(n.value)
            self.emit(OP_LOAD_ATTR, self.add_const(n.attr))
        elif isinstance(n, ast.Compare):
            self._expr(n.left)
            for comp in n.comparators:
                self._expr(comp)
                self.emit(OP_COMPARE_EQ)
        elif isinstance(n, ast.JoinedStr):
            for v in n.values:
                if isinstance(v, ast.Constant):
                    self._expr(v)
                elif isinstance(v, ast.FormattedValue):
                    self._expr(v.value)
            self.emit(OP_BUILD_STR, len(n.values))
        elif isinstance(n, ast.List):
            for e in n.elts:
                self._expr(e)
            self.emit(OP_BUILD_LIST, len(n.elts))

    def _stmt(self, n):
        if isinstance(n, ast.Expr):
            self._expr(n.value)
            self.emit(OP_POP_TOP)
        elif isinstance(n, ast.Assign):
            self._expr(n.value)
            for t in n.targets:
                nm = self._tgt(t)
                if nm:
                    self.emit(OP_STORE_NAME, self.add_const(nm))
        elif isinstance(n, ast.If):
            self._expr(n.test)
            jf = len(self.code)
            self.emit(OP_JUMP_IF, 0)
            for s in n.body:
                self._stmt(s)
            je = len(self.code)
            self.emit(OP_JUMP, 0)
            self.code[jf] = (OP_JUMP_IF, (len(self.code),))
            for s in n.orelse:
                self._stmt(s)
            self.code[je] = (OP_JUMP, (len(self.code),))
        elif isinstance(n, ast.FunctionDef):
            fc = Compiler()
            for a in n.args.args:
                fc.emit(OP_STORE_NAME, fc.add_const(a.arg))
            for s in n.body:
                fc._stmt(s)
            fc.emit(OP_RETURN)
            self.emit(OP_MAKE_FUNC, self.add_const((n.name, fc.serialize())))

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
    tree = ast.parse(source_code)
    comp = Compiler()
    for node in tree.body:
        comp._stmt(node)
    bytecode = comp.serialize()
    compressed = zlib.compress(bytecode, 9)
    xored = _xor(compressed, XOR_KEY)
    emoji_blob = _emoji(xored)
    chunks = [emoji_blob[i:i + 200] for i in range(0, len(emoji_blob), 200)]
    chunk_str = ",\n".join(f'    "{c}"' for c in chunks)

    wrapper = f'''{HEADER}
import zlib,struct
_EMOJI=[
{chunk_str}
]
_ALPHA=[
"\\U0001F600","\\U0001F601","\\U0001F602","\\U0001F603",
"\\U0001F604","\\U0001F605","\\U0001F606","\\U0001F609",
"\\U0001F60A","\\U0001F60B","\\U0001F60C","\\U0001F60D",
"\\U0001F60E","\\U0001F60F","\\U0001F610","\\U0001F611",
]
_LOOK={{c:i for i,c in enumerate(_ALPHA)}}
_s=struct;_k=0x5A

def _fe(s):
    nib=[]
    for ch in s:
        if ch in _LOOK:
            nib.append(_LOOK[ch])
    out=bytearray()
    for i in range(0,len(nib)-1,2):
        out.append((nib[i]<<4)|nib[i+1])
    return bytes(out)

_b=_fe("".join(_EMOJI))
_b=bytes(x^(_k^(i&7))for i,x in enumerate(_b))
_b=zlib.decompress(_b)

OP_LOAD_CONST=1;OP_LOAD_NAME=2;OP_STORE_NAME=3;OP_BINARY_ADD=4;OP_BINARY_SUB=5
OP_BINARY_MUL=6;OP_BINARY_DIV=7;OP_BINARY_MOD=8;OP_CALL_FUNC=9;OP_RETURN=10
OP_LOAD_ATTR=12;OP_COMPARE_EQ=13;OP_JUMP_IF=14;OP_JUMP=15
OP_LOAD_GLOBAL=16;OP_BUILD_LIST=18;OP_BUILD_STR=19;OP_POP_TOP=20;OP_MAKE_FUNC=22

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
        elif op==OP_BINARY_ADD:
            b=pop();a=pop();stack.append(a+b if a is not None and b is not None else None)
        elif op==OP_BINARY_SUB:
            b=pop();a=pop();stack.append(a-b if a is not None and b is not None else None)
        elif op==OP_BINARY_MUL:
            b=pop();a=pop();stack.append(a*b if a is not None and b is not None else None)
        elif op==OP_BINARY_DIV:
            b=pop();a=pop();stack.append(a/b if a and b else None)
        elif op==OP_BINARY_MOD:
            b=pop();a=pop();stack.append(a%b if a and b else None)
        elif op==OP_LOAD_ATTR:
            obj=pop();nm=consts[args[0]];stack.append(getattr(obj,nm,None))
        elif op==OP_CALL_FUNC:
            n=args[0];args_=[pop() for _ in range(n)][::-1];fn=pop()
            if fn is None: stack.append(None)
            else:
                try: stack.append(fn(*args_))
                except Exception: stack.append(None)
        elif op==OP_COMPARE_EQ:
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