#          Copyright Jamie Allsop 2011-2026
# Distributed under the Boost Software License, Version 1.0.
#    (See accompanying file LICENSE_1_0.txt or copy at
#          http://www.boost.org/LICENSE_1_0.txt)

#-------------------------------------------------------------------------------
#   Cov
#-------------------------------------------------------------------------------


class Cov:

    @classmethod
    def name( cls ):
        return cls.__name__.lower()


    @classmethod
    def add_options( cls, add_option ):
        add_option(
                "--cov",
                dest=cls.name(),
                action="store_true",
                topics=( "build", ),
                topic_order=30,
                help_spec={
                        "prose": (
                                "Build the coverage-instrumented variant; does "
                                "not imply --test."
                        ),
                },
        )


    @classmethod
    def add_to_env( cls, env, add_variant, add_action ):
        add_variant( cls.name(), cls() )
        add_action( cls.name(), cls() )
