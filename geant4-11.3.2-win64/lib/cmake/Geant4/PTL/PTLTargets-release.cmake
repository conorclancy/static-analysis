#----------------------------------------------------------------
# Generated CMake target import file for configuration "Release".
#----------------------------------------------------------------

# Commands may need to know the format version.
set(CMAKE_IMPORT_FILE_VERSION 1)

# Import target "PTL::ptl-shared" for configuration "Release"
set_property(TARGET PTL::ptl-shared APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(PTL::ptl-shared PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4ptl.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4ptl.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS PTL::ptl-shared )
list(APPEND _IMPORT_CHECK_FILES_FOR_PTL::ptl-shared "${_IMPORT_PREFIX}/lib/G4ptl.lib" "${_IMPORT_PREFIX}/bin/G4ptl.dll" )

# Commands beyond this point should not need to know the version.
set(CMAKE_IMPORT_FILE_VERSION)
