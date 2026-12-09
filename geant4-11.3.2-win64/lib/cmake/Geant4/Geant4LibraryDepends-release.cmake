#----------------------------------------------------------------
# Generated CMake target import file for configuration "Release".
#----------------------------------------------------------------

# Commands may need to know the format version.
set(CMAKE_IMPORT_FILE_VERSION 1)

# Import target "Geant4::G4clhep" for configuration "Release"
set_property(TARGET Geant4::G4clhep APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4clhep PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4clhep.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4clhep.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4clhep )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4clhep "${_IMPORT_PREFIX}/lib/G4clhep.lib" "${_IMPORT_PREFIX}/bin/G4clhep.dll" )

# Import target "Geant4::G4expat" for configuration "Release"
set_property(TARGET Geant4::G4expat APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4expat PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4expat.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4expat.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4expat )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4expat "${_IMPORT_PREFIX}/lib/G4expat.lib" "${_IMPORT_PREFIX}/bin/G4expat.dll" )

# Import target "Geant4::G4zlib" for configuration "Release"
set_property(TARGET Geant4::G4zlib APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4zlib PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4zlib.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4zlib.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4zlib )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4zlib "${_IMPORT_PREFIX}/lib/G4zlib.lib" "${_IMPORT_PREFIX}/bin/G4zlib.dll" )

# Import target "Geant4::G4analysis" for configuration "Release"
set_property(TARGET Geant4::G4analysis APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4analysis PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4analysis.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4analysis.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4analysis )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4analysis "${_IMPORT_PREFIX}/lib/G4analysis.lib" "${_IMPORT_PREFIX}/bin/G4analysis.dll" )

# Import target "Geant4::G4digits_hits" for configuration "Release"
set_property(TARGET Geant4::G4digits_hits APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4digits_hits PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4digits_hits.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4graphics_reps;Geant4::G4materials"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4digits_hits.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4digits_hits )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4digits_hits "${_IMPORT_PREFIX}/lib/G4digits_hits.lib" "${_IMPORT_PREFIX}/bin/G4digits_hits.dll" )

# Import target "Geant4::G4error_propagation" for configuration "Release"
set_property(TARGET Geant4::G4error_propagation APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4error_propagation PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4error_propagation.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4event"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4error_propagation.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4error_propagation )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4error_propagation "${_IMPORT_PREFIX}/lib/G4error_propagation.lib" "${_IMPORT_PREFIX}/bin/G4error_propagation.dll" )

# Import target "Geant4::G4event" for configuration "Release"
set_property(TARGET Geant4::G4event APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4event PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4event.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4graphics_reps;Geant4::G4materials;Geant4::G4processes"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4event.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4event )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4event "${_IMPORT_PREFIX}/lib/G4event.lib" "${_IMPORT_PREFIX}/bin/G4event.dll" )

# Import target "Geant4::G4geometry" for configuration "Release"
set_property(TARGET Geant4::G4geometry APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4geometry PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4geometry.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4materials"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4geometry.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4geometry )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4geometry "${_IMPORT_PREFIX}/lib/G4geometry.lib" "${_IMPORT_PREFIX}/bin/G4geometry.dll" )

# Import target "Geant4::G4global" for configuration "Release"
set_property(TARGET Geant4::G4global APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4global PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4global.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4global.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4global )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4global "${_IMPORT_PREFIX}/lib/G4global.lib" "${_IMPORT_PREFIX}/bin/G4global.dll" )

# Import target "Geant4::G4graphics_reps" for configuration "Release"
set_property(TARGET Geant4::G4graphics_reps APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4graphics_reps PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4graphics_reps.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4intercoms"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4graphics_reps.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4graphics_reps )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4graphics_reps "${_IMPORT_PREFIX}/lib/G4graphics_reps.lib" "${_IMPORT_PREFIX}/bin/G4graphics_reps.dll" )

# Import target "Geant4::G4intercoms" for configuration "Release"
set_property(TARGET Geant4::G4intercoms APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4intercoms PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4intercoms.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4intercoms.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4intercoms )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4intercoms "${_IMPORT_PREFIX}/lib/G4intercoms.lib" "${_IMPORT_PREFIX}/bin/G4intercoms.dll" )

# Import target "Geant4::G4interfaces" for configuration "Release"
set_property(TARGET Geant4::G4interfaces APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4interfaces PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4interfaces.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4interfaces.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4interfaces )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4interfaces "${_IMPORT_PREFIX}/lib/G4interfaces.lib" "${_IMPORT_PREFIX}/bin/G4interfaces.dll" )

# Import target "Geant4::G4materials" for configuration "Release"
set_property(TARGET Geant4::G4materials APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4materials PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4materials.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4zlib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4materials.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4materials )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4materials "${_IMPORT_PREFIX}/lib/G4materials.lib" "${_IMPORT_PREFIX}/bin/G4materials.dll" )

# Import target "Geant4::G4parmodels" for configuration "Release"
set_property(TARGET Geant4::G4parmodels APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4parmodels PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4parmodels.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4graphics_reps"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4parmodels.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4parmodels )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4parmodels "${_IMPORT_PREFIX}/lib/G4parmodels.lib" "${_IMPORT_PREFIX}/bin/G4parmodels.dll" )

# Import target "Geant4::G4particles" for configuration "Release"
set_property(TARGET Geant4::G4particles APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4particles PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4particles.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4particles.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4particles )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4particles "${_IMPORT_PREFIX}/lib/G4particles.lib" "${_IMPORT_PREFIX}/bin/G4particles.dll" )

# Import target "Geant4::G4geomtext" for configuration "Release"
set_property(TARGET Geant4::G4geomtext APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4geomtext PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4geomtext.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4graphics_reps"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4geomtext.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4geomtext )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4geomtext "${_IMPORT_PREFIX}/lib/G4geomtext.lib" "${_IMPORT_PREFIX}/bin/G4geomtext.dll" )

# Import target "Geant4::G4mctruth" for configuration "Release"
set_property(TARGET Geant4::G4mctruth APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4mctruth PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4mctruth.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4mctruth.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4mctruth )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4mctruth "${_IMPORT_PREFIX}/lib/G4mctruth.lib" "${_IMPORT_PREFIX}/bin/G4mctruth.dll" )

# Import target "Geant4::G4physicslists" for configuration "Release"
set_property(TARGET Geant4::G4physicslists APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4physicslists PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4physicslists.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4track"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4physicslists.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4physicslists )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4physicslists "${_IMPORT_PREFIX}/lib/G4physicslists.lib" "${_IMPORT_PREFIX}/bin/G4physicslists.dll" )

# Import target "Geant4::G4processes" for configuration "Release"
set_property(TARGET Geant4::G4processes APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4processes PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4processes.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4analysis;Geant4::G4zlib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4processes.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4processes )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4processes "${_IMPORT_PREFIX}/lib/G4processes.lib" "${_IMPORT_PREFIX}/bin/G4processes.dll" )

# Import target "Geant4::G4readout" for configuration "Release"
set_property(TARGET Geant4::G4readout APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4readout PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4readout.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4event;Geant4::G4run"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4readout.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4readout )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4readout "${_IMPORT_PREFIX}/lib/G4readout.lib" "${_IMPORT_PREFIX}/bin/G4readout.dll" )

# Import target "Geant4::G4run" for configuration "Release"
set_property(TARGET Geant4::G4run APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4run PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4run.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4geometry;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4materials;Geant4::G4track"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4run.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4run )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4run "${_IMPORT_PREFIX}/lib/G4run.lib" "${_IMPORT_PREFIX}/bin/G4run.dll" )

# Import target "Geant4::G4track" for configuration "Release"
set_property(TARGET Geant4::G4track APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4track PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4track.lib"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4track.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4track )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4track "${_IMPORT_PREFIX}/lib/G4track.lib" "${_IMPORT_PREFIX}/bin/G4track.dll" )

# Import target "Geant4::G4tracking" for configuration "Release"
set_property(TARGET Geant4::G4tracking APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4tracking PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4tracking.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4graphics_reps"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4tracking.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4tracking )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4tracking "${_IMPORT_PREFIX}/lib/G4tracking.lib" "${_IMPORT_PREFIX}/bin/G4tracking.dll" )

# Import target "Geant4::G4FR" for configuration "Release"
set_property(TARGET Geant4::G4FR APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4FR PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4FR.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4modeling"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4FR.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4FR )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4FR "${_IMPORT_PREFIX}/lib/G4FR.lib" "${_IMPORT_PREFIX}/bin/G4FR.dll" )

# Import target "Geant4::G4visHepRep" for configuration "Release"
set_property(TARGET Geant4::G4visHepRep APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4visHepRep PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4visHepRep.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4geometry;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4materials;Geant4::G4modeling;Geant4::G4tracking"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4visHepRep.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4visHepRep )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4visHepRep "${_IMPORT_PREFIX}/lib/G4visHepRep.lib" "${_IMPORT_PREFIX}/bin/G4visHepRep.dll" )

# Import target "Geant4::G4RayTracer" for configuration "Release"
set_property(TARGET Geant4::G4RayTracer APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4RayTracer PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4RayTracer.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4event;Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4modeling;Geant4::G4particles;Geant4::G4processes;Geant4::G4run;Geant4::G4track;Geant4::G4tracking"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4RayTracer.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4RayTracer )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4RayTracer "${_IMPORT_PREFIX}/lib/G4RayTracer.lib" "${_IMPORT_PREFIX}/bin/G4RayTracer.dll" )

# Import target "Geant4::G4Tree" for configuration "Release"
set_property(TARGET Geant4::G4Tree APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4Tree PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4Tree.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4materials;Geant4::G4modeling"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4Tree.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4Tree )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4Tree "${_IMPORT_PREFIX}/lib/G4Tree.lib" "${_IMPORT_PREFIX}/bin/G4Tree.dll" )

# Import target "Geant4::G4VRML" for configuration "Release"
set_property(TARGET Geant4::G4VRML APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4VRML PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4VRML.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4modeling"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4VRML.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4VRML )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4VRML "${_IMPORT_PREFIX}/lib/G4VRML.lib" "${_IMPORT_PREFIX}/bin/G4VRML.dll" )

# Import target "Geant4::G4GMocren" for configuration "Release"
set_property(TARGET Geant4::G4GMocren APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4GMocren PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4GMocren.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4digits_hits;Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4materials;Geant4::G4modeling;Geant4::G4tracking"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4GMocren.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4GMocren )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4GMocren "${_IMPORT_PREFIX}/lib/G4GMocren.lib" "${_IMPORT_PREFIX}/bin/G4GMocren.dll" )

# Import target "Geant4::G4vis_management" for configuration "Release"
set_property(TARGET Geant4::G4vis_management APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4vis_management PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4vis_management.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4event;Geant4::G4geometry;Geant4::G4interfaces;Geant4::G4materials;Geant4::G4particles;Geant4::G4run;Geant4::G4tracking"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4vis_management.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4vis_management )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4vis_management "${_IMPORT_PREFIX}/lib/G4vis_management.lib" "${_IMPORT_PREFIX}/bin/G4vis_management.dll" )

# Import target "Geant4::G4modeling" for configuration "Release"
set_property(TARGET Geant4::G4modeling APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4modeling PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4modeling.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4event;Geant4::G4materials;Geant4::G4run"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4modeling.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4modeling )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4modeling "${_IMPORT_PREFIX}/lib/G4modeling.lib" "${_IMPORT_PREFIX}/bin/G4modeling.dll" )

# Import target "Geant4::G4ToolsSG" for configuration "Release"
set_property(TARGET Geant4::G4ToolsSG APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4ToolsSG PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4ToolsSG.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4geometry;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4modeling"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4ToolsSG.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4ToolsSG )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4ToolsSG "${_IMPORT_PREFIX}/lib/G4ToolsSG.lib" "${_IMPORT_PREFIX}/bin/G4ToolsSG.dll" )

# Import target "Geant4::G4OpenGL" for configuration "Release"
set_property(TARGET Geant4::G4OpenGL APPEND PROPERTY IMPORTED_CONFIGURATIONS RELEASE)
set_target_properties(Geant4::G4OpenGL PROPERTIES
  IMPORTED_IMPLIB_RELEASE "${_IMPORT_PREFIX}/lib/G4OpenGL.lib"
  IMPORTED_LINK_DEPENDENT_LIBRARIES_RELEASE "Geant4::G4geometry;Geant4::G4global;Geant4::G4graphics_reps;Geant4::G4intercoms;Geant4::G4modeling;Geant4::G4run"
  IMPORTED_LOCATION_RELEASE "${_IMPORT_PREFIX}/bin/G4OpenGL.dll"
  )

list(APPEND _IMPORT_CHECK_TARGETS Geant4::G4OpenGL )
list(APPEND _IMPORT_CHECK_FILES_FOR_Geant4::G4OpenGL "${_IMPORT_PREFIX}/lib/G4OpenGL.lib" "${_IMPORT_PREFIX}/bin/G4OpenGL.dll" )

# Commands beyond this point should not need to know the version.
set(CMAKE_IMPORT_FILE_VERSION)
