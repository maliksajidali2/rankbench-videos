import ctypes as ct,errno,socket
lib=ct.CDLL('libseccomp.so.2')
lib.seccomp_init.restype=ct.c_void_p
ctx=ct.c_void_p(lib.seccomp_init(0x7fff0000))
assert ctx
for syscall in [b'socket',b'connect',b'sendto',b'sendmsg',b'sendmmsg',b'io_uring_setup']:
    nr=lib.seccomp_syscall_resolve_name(syscall)
    assert nr>=0
    assert lib.seccomp_rule_add(ctx,0x50000|errno.EPERM,nr,0)==0
assert lib.seccomp_load(ctx)==0
try:socket.socket()
except PermissionError:print('Network blocked',flush=True)
else:raise RuntimeError('Network not blocked')
import onnxruntime as ort
ort.disable_telemetry_events()
print('Telemetry disabled',flush=True)
