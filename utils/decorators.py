def swagger_auto_tags_viewset(names, decorator):

    if names == "__all__":
        names = [
            "create",
            "retrieve",
            "update",
            "partial_update",
            "destroy",
            "list",
        ]

    def decorate(cls):
        extra_action = cls.get_extra_actions()
        extra_action_name = [func.__name__ for func in extra_action]
        for name in set(names + extra_action_name):
            method = getattr(cls, name)
            setattr(cls, name, decorator(method))
        return cls

    return decorate