cmake_minimum_required(VERSION 3.8)
project(rosidl_protozero_tests)

find_package(ament_cmake REQUIRED)
find_package(rosidl_default_generators REQUIRED)
find_package(rosidl_protozero_cmake REQUIRED)
find_package(rosidl_protozero_generator_cpp REQUIRED)
find_package(rosidl_protozero_runtime REQUIRED)

rosidl_protozero_generate_interfaces(${PROJECT_NAME}
  "proto/base.proto"
  "proto/legacy.proto"
  INCLUDE_DIR_TUPLES "proto"
)

add_executable(interop_tool src/interop_tool.cpp)
ament_target_dependencies(interop_tool rosidl_protozero_runtime)
# __rosidl_protozero_generator_cpp carries the generated pbf headers as build
# outputs and exports their include directory.
target_link_libraries(interop_tool
  "${PROJECT_NAME}__rosidl_generator_cpp"
  "${PROJECT_NAME}__rosidl_protozero_generator_cpp"
)
install(
  TARGETS interop_tool
  DESTINATION "lib/${PROJECT_NAME}"
)

if (BUILD_TESTING)
  find_package(ament_cmake_gtest REQUIRED)
  find_package(ament_cmake_pytest REQUIRED)

  ament_add_gtest(test_codegen src/test_codegen.cpp)
  ament_target_dependencies(test_codegen rosidl_protozero_runtime)
  target_link_libraries(test_codegen
    "${PROJECT_NAME}__rosidl_generator_cpp"
    "${PROJECT_NAME}__rosidl_protozero_generator_cpp"
  )

  ament_add_pytest_test(test_interop test/test_interop.py TIMEOUT 120)
endif ()

ament_package()
