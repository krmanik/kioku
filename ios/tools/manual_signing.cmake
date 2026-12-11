# Manual App Store signing of the Kioku target, for CI (tools/testflight.sh
# with KIOKU_SIGN_PROFILE, .github/workflows/testflight.yml), where there is a
# distribution certificate and an App Store provisioning profile but no
# Xcode account for automatic signing.
#
# Passed as CMAKE_PROJECT_INCLUDE rather than set in CMakeLists.txt, so that
# it also works when the workflow rebuilds an older tag. Setting these on the
# xcodebuild command line instead would reach the static library targets
# (pyqt6_*), and Xcode refuses a provisioning profile there.
cmake_language(DEFER CALL set_target_properties Kioku PROPERTIES
    XCODE_ATTRIBUTE_CODE_SIGN_STYLE Manual
    XCODE_ATTRIBUTE_CODE_SIGN_IDENTITY "Apple Distribution"
    XCODE_ATTRIBUTE_PROVISIONING_PROFILE_SPECIFIER "${KIOKU_SIGN_PROFILE}")
