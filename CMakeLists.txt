cmake_minimum_required(VERSION 3.16)

project(NS3Factory LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

if(MSVC)
  add_compile_options(/utf-8)
endif()

add_executable(ns3_factory_demo
  src/main.cpp
  src/config/config_loader.cpp
  src/core/bootstrap_scenario_assembler.cpp
  src/core/console_simulation_manager.cpp
  src/protocol/mac_scheduler.cpp
  src/protocol/routing_table.cpp
  src/measurement/default_measurement_engine.cpp
  src/measurement/adaptive_ranging_engine.cpp
  src/measurement/measurement_factory.cpp
  src/mobility/random_waypoint.cpp
  src/noise/constant_noise_model.cpp
  src/noise/wenz_noise_model.cpp
  src/noise/composite_noise_model.cpp
  src/noise/noise_factory.cpp
  src/propagation/simple_transmission.cpp
  src/propagation/ssp_ray_transmission.cpp
  src/propagation/bellhop_transmission.cpp
  src/propagation/arrivals_computer.cpp
  src/propagation/arrivals_database.cpp
  src/propagation/nlos_detector.cpp
  src/hil/hil_container_bridge.cpp
)

target_include_directories(ns3_factory_demo
  PRIVATE
    include
)

if(WIN32)
  target_link_libraries(ns3_factory_demo PRIVATE ws2_32)
endif()

set_target_properties(ns3_factory_demo PROPERTIES
  RUNTIME_OUTPUT_DIRECTORY "${CMAKE_BINARY_DIR}/bin"
)