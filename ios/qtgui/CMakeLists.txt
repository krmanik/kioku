# The patched sources of QtGui, compiled the way qtbase src/gui/CMakeLists.txt
# does: tools/build_qt_gui.sh drives it and puts the objects in place of their
# copies in the prebuilt static QtGui.framework. Only the files that
# ios/patches/qtgui-*.patch change.
cmake_minimum_required(VERSION 3.21)
project(qtgui LANGUAGES CXX OBJCXX)

set(QTBASE_SRC "" CACHE PATH "qtbase source tree")
find_package(Qt6 REQUIRED COMPONENTS Core Gui CorePrivate GuiPrivate)

set(SRC ${QTBASE_SRC}/src/gui)
set(SOURCES rhi/qrhimetal.mm)
list(TRANSFORM SOURCES PREPEND ${SRC}/)

add_library(qtgui OBJECT ${SOURCES})
set_target_properties(qtgui PROPERTIES
    CXX_VISIBILITY_PRESET hidden
    OBJCXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN ON
)
target_include_directories(qtgui PRIVATE ${SRC}/rhi)
# Qt's own build of these sources (ninja -t commands in build_qt_sim.sh's tree).
# QT_BUILDING_QT puts the logging categories in the namespace QtGui defines them
# in; without it the object refers to symbols QtGui doesn't have.
target_compile_definitions(qtgui PRIVATE
    QT_BUILD_GUI_LIB QT_BUILDING_QT NDEBUG QT_NO_DEBUG QT_NO_EXCEPTIONS
    QT_ASCII_CAST_WARNINGS QT_DEPRECATED_WARNINGS QT_EXPLICIT_QFILE_CONSTRUCTION_FROM_PATH
    QT_LEAN_HEADERS=1 QT_MOC_COMPAT QT_NO_CAST_TO_ASCII QT_NO_CONTEXTLESS_CONNECT
    QT_NO_FOREACH QT_NO_JAVA_STYLE_ITERATORS QT_NO_NARROWING_CONVERSIONS_IN_CONNECT
    QT_NO_QASCONST QT_NO_QEXCHANGE QT_NO_QSNPRINTF QT_NO_SINGLE_ARGUMENT_QHASH_OVERLOAD=1
    QT_NO_STD_FORMAT_SUPPORT QT_NO_URL_CAST_FROM_STRING QT_NO_USING_NAMESPACE
    QT_USE_NODISCARD_FILE_OPEN QT_USE_QSTRINGBUILDER
    _LIBCPP_HARDENING_MODE=_LIBCPP_HARDENING_MODE_FAST)
target_compile_options(qtgui PRIVATE
    -fno-exceptions -fstack-protector-strong -fno-objc-msgsend-selector-stubs
    -ftrivial-auto-var-init=pattern -fapplication-extension)
target_link_libraries(qtgui PRIVATE Qt6::Core Qt6::CorePrivate Qt6::Gui Qt6::GuiPrivate)
