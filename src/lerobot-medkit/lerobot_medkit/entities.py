# Copyright 2026 ahmedsleem109
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""What a LeRobot setup looks like in ros2_medkit: one component and its apps.

The gateway plugin `lerobot` (src/ros2_medkit_plugins/ros2_medkit_lerobot)
turns this description into entities:

- the component `<robot id>-lerobot`: this LeRobot, driving this robot;
- the app `<component>-policy`: the policy it runs;
- the app `<component>-medkit`: lerobot-medkit, watching it.

All three are external entities: a fault reported with one of these ids as
`source_id` is listed on that entity.
"""

import re

VERSION = 1


def _features(policy):
    features = getattr(getattr(policy, 'config', None), 'input_features', None) or {}
    return [key for key in features if str(key).startswith('observation.')]


def _entity_id(text):
    return re.sub(r'[^A-Za-z0-9_-]+', '_', str(text)).strip('_')[:240] or 'lerobot'


def code_prefix(config, component):
    """`config.code_prefix`, else the component id in capitals with `_` for anything else."""
    return config.code_prefix or re.sub(r'[^A-Z0-9]+', '_', component.upper()).strip('_')


def component_id(config, robot=None):
    """`config.component_id`, else `<robot id>-lerobot`, else `lerobot`."""
    if config.component_id:
        return config.component_id
    name = getattr(robot, 'id', None) or getattr(robot, 'name', None)
    return f'{_entity_id(name)}-lerobot' if name else 'lerobot'


def topic_namespace(config, component):
    """Where the policy app's topics go: `topics.namespace`, else /lerobot/<component>."""
    return config.topics.namespace or '/lerobot/' + re.sub(r'[^A-Za-z0-9_]', '_', component)


def topic_names(config, component, input_features):
    """Topic of each observation key the policy gets, plus action and inference_ms."""
    ns = topic_namespace(config, component)
    topics = {key: ns + '/' + key.replace('.', '/') for key in input_features}
    topics['action'] = f'{ns}/action'
    topics['inference_ms'] = f'{ns}/inference_ms'
    return topics


def describe(policy, config, robot=None, version=''):
    """Describe the setup of `policy` (and `robot`) as the gateway plugin reads it."""
    component = component_id(config, robot)
    policy_config = getattr(policy, 'config', None)
    policy_type = getattr(policy_config, 'type', None) or type(policy).__name__
    path = getattr(policy_config, 'pretrained_path', None)
    robot_text = ''
    if robot is not None:
        robot_type = getattr(robot, 'robot_type', None) or getattr(robot, 'name', '?')
        robot_text = f" driving {robot_type} '{getattr(robot, 'id', None)}'"
    return {
        'version': VERSION,
        'component': {
            'id': component,
            'name': f'LeRobot ({component.removesuffix("-lerobot")})',
            'description': f'LeRobot running the {policy_type} policy{robot_text}',
        },
        'apps': [
            {
                'id': f'{component}-policy',
                'name': 'policy',
                'description': f'{policy_type} policy' + (f' from {path}' if path else ''),
                'topics': sorted(topic_names(config, component, _features(policy)).values())
                if config.topics.enabled
                else [],
            },
            {
                'id': f'{component}-medkit',
                'name': 'medkit',
                'description': f'lerobot-medkit {version}'.strip(),
            },
        ],
    }
