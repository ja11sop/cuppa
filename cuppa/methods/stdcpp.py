
#          Copyright Jamie Allsop 2011-2015
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   StdCpp method
#-------------------------------------------------------------------------------

from cuppa.colourise import as_error, as_notice
from cuppa.log import logger


class StdCppMethod:

    stdcpp_choices = (
        "c++98", "c++03", "c++0x", "c++11", "c++1y", "c++14",
        "c++1z", "c++17",
        "c++2a", "c++20",
        "c++2b", "c++23",
        "c++2c", "c++26",
        "c++latest",
    )

    @classmethod
    def add_options( cls, add_option ):

        add_option(
                "--stdcpp",
                dest="stdcpp",
                choices=cls.stdcpp_choices,
                nargs=1,
                action="store",
                topics=( "toolchains", "build", "cxx-modules", "cxx-profiles" ),
                topic_order=90,
                help_spec={
                        "overview": (
                                "Override the default language compliance of "
                                "your C++ compiler (which by default is the "
                                "highest compliance available)."
                        ),
                        "choice_help": tuple(
                                ( name, None, None )
                                for name in cls.stdcpp_choices
                        ),
                },
        )

    @classmethod
    def get_options( cls, env ):
        env['stdcpp'] = env.get_option( 'stdcpp' )


    def __init__( self ):
        pass


    def __call__( self, env, standard ):
        # Dialect/flag configuration only; this method does not create targets.
        # NotifyProgress is for build action nodes emitted by builders.
        if standard not in self.stdcpp_choices:
            logger.error( "[{}] not in allowed list {}".format( as_error( standard ), as_notice( self.stdcpp_choices ) ) )
            return None
        env[ 'stdcpp' ] = standard
        toolchain = env['toolchain']
        flag = toolchain.stdcpp_flag_for( standard )
        env.ReplaceFlags( [ flag ] )
        return None


    @classmethod
    def add_to_env( cls, cuppa_env ):
        cuppa_env.add_method( "StdCpp", cls() )

