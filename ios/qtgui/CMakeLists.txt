# The patched sources of QtGui, compiled the way qtbase src/gui/CMakeLists.txt
# does: tools/build_qt_gui.sh drives it and puts the objects in place of their
# copies in the prebuilt static QtGui.framework. Only the files that
# ios/patches/qtgui-*.patch change.
cmake_minimum_required(VERSION 3.21)
project(qtgui LANGUAGES CXX OBJCXX)

set(QTBASE_SRC "" CACHE PATH "qtbase source tree")
find_package(Qt6 REQUIRED COMPONENTS Core Gui CorePrivate GuiPrivate)

set(SRC ${QTBASE_SRC}/src/gui)
set(SOURCES rhi/qrhimetal.mm kernel/qguiapplication.cpp)
list(TRANSFORM SOURCES PREPEND ${SRC}/)

add_library(qtgui OBJECT ${SOURCES})

# qguiapplication.cpp includes its moc output, which QtGui's archive keeps in
# qguiapplication.cpp.o. No AUTOMOC: it would add a mocs_compilation object,
# and build_qt_gui.sh would put that in place of QtGui's own.
set(MOC_DIR ${CMAKE_CURRENT_BINARY_DIR}/moc)
# moc sees what AUTOMOC would show it: the compiler's predefined macros, the
# target's definitions and Qt's headers (frameworks, hence -F). Without them it
# drops the deprecated signals (#if QT_DEPRECATED_SINCE) and the meta-object
# no longer matches QtGui's.
execute_process(
    COMMAND ${CMAKE_CXX_COMPILER} -std=gnu++17 -w -dM -E -x c++ /dev/null
    OUTPUT_FILE ${CMAKE_CURRENT_BINARY_DIR}/moc_predefs.h COMMAND_ERROR_IS_FATAL ANY)
get_target_property(QTCORE_LOCATION Qt6::Core IMPORTED_LOCATION_RELEASE)
cmake_path(GET QTCORE_LOCATION PARENT_PATH QT_FRAMEWORK_DIR)
cmake_path(GET QT_FRAMEWORK_DIR PARENT_PATH QT_FRAMEWORK_DIR)
set(MOC_DEFINITIONS "$<TARGET_PROPERTY:qtgui,COMPILE_DEFINITIONS>")
set(MOC_INCLUDES
    "$<TARGET_PROPERTY:Qt6::Core,INTERFACE_INCLUDE_DIRECTORIES>"
    "$<TARGET_PROPERTY:Qt6::Gui,INTERFACE_INCLUDE_DIRECTORIES>")
add_custom_command(
    OUTPUT ${MOC_DIR}/moc_qguiapplication.cpp
    COMMAND ${CMAKE_COMMAND} -E make_directory ${MOC_DIR}
    COMMAND Qt6::moc --include ${CMAKE_CURRENT_BINARY_DIR}/moc_predefs.h
        "-D$<JOIN:${MOC_DEFINITIONS},;-D>" -F${QT_FRAMEWORK_DIR} "-I$<JOIN:${MOC_INCLUDES},;-I>"
        ${SRC}/kernel/qguiapplication.h -o ${MOC_DIR}/moc_qguiapplication.cpp
    DEPENDS ${SRC}/kernel/qguiapplication.h
    COMMAND_EXPAND_LISTS VERBATIM)
# Qt generates this header with tracegen; with tracing off (iOS) it is only
# this include
file(WRITE ${MOC_DIR}/qtgui_tracepoints_p.h "#include <private/qtrace_p.h>\n")
add_custom_target(qtgui_moc DEPENDS ${MOC_DIR}/moc_qguiapplication.cpp)
add_dependencies(qtgui qtgui_moc)
set_target_properties(qtgui PROPERTIES
    CXX_VISIBILITY_PRESET hidden
    OBJCXX_VISIBILITY_PRESET hidden
    VISIBILITY_INLINES_HIDDEN ON
)
target_include_directories(qtgui PRIVATE ${SRC}/rhi ${SRC}/kernel ${MOC_DIR})
# Qt's own build of these sources (ninja -t commands in build_qt_sim.sh's tree).
# QT_BUILDING_QT puts the logging categories in the namespace QtGui defines them
# in; without it the object refers to symbols QtGui doesn't have.
target_compile_definitions(qtgui PRIVATE
    QT_BUILD_GUI_LIB QT_BUILDING_QT NDEBUG QT_QPA_DEFAULT_PLATFORM_NAME="ios" QT_NO_DEBUG QT_NO_EXCEPTIONS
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
