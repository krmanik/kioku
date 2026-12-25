// Kioku for iOS: starts an embedded CPython that runs the unmodified Anki
// desktop app (aqt). PyQt6, sip and the Rust extension modules are linked
// statically into this binary and registered as built-in modules; the
// standard library comes from the BeeWare Python.framework.

#import <Foundation/Foundation.h>
#import <JavaScriptCore/JavaScriptCore.h>
#import <UIKit/UIKit.h>
#import <objc/runtime.h>
#include <Python.h>
#include <pthread.h>
#include <sys/resource.h>

extern "C" {
PyObject *PyInit_sip(void);
PyObject *PyInit_QtCore(void);
PyObject *PyInit_QtGui(void);
PyObject *PyInit_QtWidgets(void);
PyObject *PyInit_QtNetwork(void);
PyObject *PyInit_QtSvg(void);
PyObject *PyInit__rsbridge(void);
PyObject *PyInit_orjson(void);
PyObject *PyInit_rpds(void);
PyObject *PyInit__mupdf(void);
PyObject *PyInit__extra(void);
PyObject *PyInit__kioku_programs(void);
}

static void fail(const char *what, PyStatus status) {
    NSLog(@"Kioku: %s failed: %s", what, status.err_msg ? status.err_msg : "?");
    exit(1);
}

static void append_path(PyConfig *config, NSString *path) {
    wchar_t *w = Py_DecodeLocale(path.UTF8String, NULL);
    PyStatus status = PyWideStringList_Append(&config->module_search_paths, w);
    PyMem_RawFree(w);
    if (PyStatus_Exception(status)) fail("module path", status);
}

// Qt runs main() on a 512 KB stack reserved inside the main thread's stack
// and lowers RLIMIT_STACK to that size meanwhile; QApplication::exec() then
// jumps back to UIApplicationMain's frames, below that block. WebKit takes
// the main thread's stack bounds from RLIMIT_STACK once, when it first sees
// the thread (our first WKWebView, inside main()), so later it found the
// stack pointer outside them and stopped the app (JSC::sanitizeStackForVM)
// on iOS 18 (iOS 27 refuses Qt's lower limit). Raising the limit again
// doesn't help there, so let WebKit see the thread before Qt starts, while
// the limit still covers the whole stack.
static rlim_t stack_limit_at_start;

__attribute__((constructor)) static void set_webkit_stack_bounds(void) {
    struct rlimit limit;
    if (getrlimit(RLIMIT_STACK, &limit) == 0)
        stack_limit_at_start = limit.rlim_cur;
    @autoreleasepool {
        [[[JSVirtualMachine alloc] init] release];
    }
}

// The Home Screen quick action "Start in Safe Mode" (Info.plist
// UIApplicationShortcutItems) leaves a request in Documents that
// kioku/safemode.py takes: Anki without add-ons. Qt's scene delegate
// ignores shortcut items. Opening the app with one, it comes with the
// scene's connection options; while the app runs, to
// windowScene:performActionForShortcutItem:completionHandler:.
static NSString *const safe_mode_shortcut = @"io.ankidesk.kioku.safe-mode";

static void request_safe_mode(UIApplicationShortcutItem *item) {
    if (![item.type isEqualToString:safe_mode_shortcut]) return;
    NSString *docs = NSSearchPathForDirectoriesInDomains(NSDocumentDirectory, NSUserDomainMask, YES).firstObject;
    [[NSData data] writeToFile:[docs stringByAppendingPathComponent:@".kioku-safe-mode"] atomically:YES];
}

__attribute__((constructor)) static void take_safe_mode_shortcut(void) {
    Class delegate = objc_getClass("QIOSWindowSceneDelegate");
    if (!delegate) return;
    SEL connect = @selector(scene:willConnectToSession:options:);
    Method method = class_getInstanceMethod(delegate, connect);
    if (method) {
        typedef void (*Connect)(id, SEL, UIScene *, UISceneSession *, UISceneConnectionOptions *);
        Connect original = (Connect)method_getImplementation(method);
        method_setImplementation(method, imp_implementationWithBlock(
            ^(id self, UIScene *scene, UISceneSession *session, UISceneConnectionOptions *options) {
                if (options.shortcutItem) request_safe_mode(options.shortcutItem);
                original(self, connect, scene, session, options);
            }));
    }
    class_addMethod(delegate, @selector(windowScene:performActionForShortcutItem:completionHandler:),
                    imp_implementationWithBlock(
                        ^(id self, UIWindowScene *scene, UIApplicationShortcutItem *item, void (^done)(BOOL)) {
                            request_safe_mode(item);
                            if (done) done(YES);
                        }),
                    "v@:@@@?");
}

// iOS 27 counts -[UIApplication sendEvent:] calls that haven't returned yet
// (the 4-bit sendEventNestingLevel in UIApplication's flags) and stops the
// app at the fifth. A dialog that a key opened runs its event loop (exec())
// inside that call, and UIKit's own bookkeeping doesn't allow for it:
// _drainPostSendEventBlocks, run after an event in the inner loop, finds the
// count above 0 and sets it to 0. The outer calls still take their 1 off when
// the dialogs close, 0 - 1 wraps round to 15 and with two of them to 14, and
// the next touch looks like the fifteenth nested event. So each call puts the
// count back to what it found, and enters with at most 3 (dialogs opened from
// dialogs reach 5 by themselves).
static struct {
    ptrdiff_t offset;  // of the 64-bit word in UIApplication
    int shift;
} event_nesting;
static void (*send_event)(id, SEL, UIEvent *);

static unsigned get_event_nesting(id app) {
    uint64_t word;
    memcpy(&word, (char *)app + event_nesting.offset, sizeof word);
    return (word >> event_nesting.shift) & 15;
}

static void set_event_nesting(id app, unsigned level) {
    char *address = (char *)app + event_nesting.offset;
    uint64_t word;
    memcpy(&word, address, sizeof word);
    word = (word & ~(15ULL << event_nesting.shift)) | ((uint64_t)level << event_nesting.shift);
    memcpy(address, &word, sizeof word);
}

static void send_event_keeping_count(id app, SEL cmd, UIEvent *event) {
    unsigned level = get_event_nesting(app);
    if (level > 3) set_event_nesting(app, 3);
    send_event(app, cmd, event);
    set_event_nesting(app, level);
}

__attribute__((constructor)) static void keep_event_nesting_count(void) {
    // The flags are one struct of bit-fields: {?="name"b1"name"b4...}.
    // Without the counter (before iOS 27), or with anything unexpected in
    // there, UIKit is left alone.
    Ivar flags = class_getInstanceVariable([UIApplication class], "_applicationFlags");
    const char *at = flags ? ivar_getTypeEncoding(flags) : NULL;
    at = at ? strchr(at, '=') : NULL;
    if (!at) return;
    const char *field = "sendEventNestingLevel";
    for (int bit = 0; *++at == '"';) {
        const char *name = at + 1;
        const char *end = strchr(name, '"');
        if (!end || end[1] != 'b') return;
        char *next;
        long width = strtol(end + 2, &next, 10);
        if ((size_t)(end - name) == strlen(field) && strncmp(name, field, end - name) == 0) {
            if (width != 4 || bit % 64 > 60) return;
            event_nesting = {ivar_getOffset(flags) + bit / 64 * 8, bit % 64};
            Method method = class_getInstanceMethod([UIApplication class], @selector(sendEvent:));
            send_event = (void (*)(id, SEL, UIEvent *))method_getImplementation(method);
            method_setImplementation(method, (IMP)send_event_keeping_count);
            return;
        }
        bit += (int)width;
        at = next - 1;
    }
}

int main(int argc, char *argv[]) {
    @autoreleasepool {
        struct rlimit limit;
        if (getrlimit(RLIMIT_STACK, &limit) == 0 && limit.rlim_cur != stack_limit_at_start)
            NSLog(@"Kioku: RLIMIT_STACK %llu at start, %llu in main()",
                  (unsigned long long)stack_limit_at_start, (unsigned long long)limit.rlim_cur);

        NSString *res = [[NSBundle mainBundle] resourcePath];

        PyImport_AppendInittab("PyQt6.sip", PyInit_sip);
        PyImport_AppendInittab("PyQt6.QtCore", PyInit_QtCore);
        PyImport_AppendInittab("PyQt6.QtGui", PyInit_QtGui);
        PyImport_AppendInittab("PyQt6.QtWidgets", PyInit_QtWidgets);
        PyImport_AppendInittab("PyQt6.QtNetwork", PyInit_QtNetwork);
        PyImport_AppendInittab("PyQt6.QtSvg", PyInit_QtSvg);
        PyImport_AppendInittab("anki._rsbridge", PyInit__rsbridge);
        PyImport_AppendInittab("orjson.orjson", PyInit_orjson);
        PyImport_AppendInittab("rpds", PyInit_rpds);
        PyImport_AppendInittab("pymupdf._mupdf", PyInit__mupdf);
        PyImport_AppendInittab("pymupdf._extra", PyInit__extra);
        PyImport_AppendInittab("_kioku_programs", PyInit__kioku_programs);

        PyPreConfig preconfig;
        PyPreConfig_InitIsolatedConfig(&preconfig);
        preconfig.utf8_mode = 1;
        PyStatus status = Py_PreInitialize(&preconfig);
        if (PyStatus_Exception(status)) fail("pre-init", status);

        PyConfig config;
        PyConfig_InitIsolatedConfig(&config);
#if PY_VERSION_HEX >= 0x030E0000
        // stdout/stderr also to the system log (3.14+); Documents/kioku.log
        // gets them either way (kioku/__main__.py)
        config.use_system_logger = 1;
#endif
        config.buffered_stdio = 0;
        config.write_bytecode = 0;
        config.install_signal_handlers = 1;

        NSString *home = [res stringByAppendingPathComponent:@"python"];
        wchar_t *whome = Py_DecodeLocale(home.UTF8String, NULL);
        status = PyConfig_SetString(&config, &config.home, whome);
        PyMem_RawFree(whome);
        if (PyStatus_Exception(status)) fail("home", status);

        NSString *stdlib = [home stringByAppendingPathComponent:@"lib/python" KIOKU_PYTHON_VERSION];  // from CMake
        config.module_search_paths_set = 1;
        append_path(&config, [res stringByAppendingPathComponent:@"app"]);
        append_path(&config, [res stringByAppendingPathComponent:@"app_packages"]);
        append_path(&config, stdlib);
        append_path(&config, [stdlib stringByAppendingPathComponent:@"lib-dynload"]);

        status = PyConfig_SetBytesArgv(&config, argc, argv);
        if (PyStatus_Exception(status)) fail("argv", status);
        status = PyConfig_SetString(&config, &config.run_module, L"kioku");
        if (PyStatus_Exception(status)) fail("run_module", status);

        status = Py_InitializeFromConfig(&config);
        PyConfig_Clear(&config);
        if (PyStatus_Exception(status)) fail("init", status);

#if PY_VERSION_HEX >= 0x030E0000
        // Python 3.14+ takes the main thread's stack bounds from pthread here, inside
        // Qt's 512 KB block, and then runs below it in exec(). Seeing the stack
        // pointer under its limit, it took every object freed on the main thread
        // for deep recursion and parked it in its trashcan for good: nothing was
        // freed, and add-ons' sqlite3 statements stayed active. Give it the
        // whole stack, as WebKit has above.
        char *stack_top = (char *)pthread_get_stackaddr_np(pthread_self());
        rlim_t stack_size = stack_limit_at_start && stack_limit_at_start != RLIM_INFINITY
            ? stack_limit_at_start : 8 * 1024 * 1024;
        if (PyUnstable_ThreadState_SetStackProtection(PyThreadState_Get(),
                                                      stack_top - stack_size, stack_size) < 0)
            PyErr_Print();
#endif
        // (3.13 counts C recursion instead of checking the stack, no bounds
        // to fix)
    }
    return Py_RunMain();
}
